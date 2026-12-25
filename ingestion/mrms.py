"""NOAA MRMS hourly analyses from dynamical.org (Icechunk/Zarr, CC-BY-4.0).

Attribution: "NOAA NWS NCEP MRMS data processed by dynamical.org from NOAA NCEP, NOAA
Open Data Dissemination and Iowa Mesonet archives."

Cache layout under `cache_dir`:
    mrms/<variable>/<YYYY-MM-DD>.zarr   24 hourly steps on the native 0.01 deg grid

`time` t labels the hour ending at t. Precipitation variables are average rates over
that hour in kg m-2 s-1 (= mm/s); see `rate_to_hourly_mm`.
"""

from pathlib import Path

import dynamical_catalog
import numpy as np
import pandas as pd
import pyproj
import scipy.sparse
import xarray as xr

from . import _cache, constants

PRODUCT = "mrms"
SECONDS_PER_HOUR = 3600


def _check_cached_box(cache_dir, lat: np.ndarray, lon: np.ndarray) -> None:
    """Raise if day files already in `cache_dir` cover a different lat/lon box."""
    product_dir = Path(cache_dir) / PRODUCT
    existing = (
        next(iter(sorted(product_dir.glob("*/*.zarr"))), None)
        if product_dir.exists()
        else None
    )
    if existing is None:
        return
    cached = _cache.open_zarr(existing)
    if not (
        np.array_equal(cached.latitude.values, lat)
        and np.array_equal(cached.longitude.values, lon)
    ):
        raise ValueError(
            f"{cache_dir} already holds MRMS for a different bbox (see {existing}); "
            "use the same bbox or a new cache_dir"
        )


def download(
    dataset_id: str,
    bbox: tuple[float, float, float, float],
    start: str | pd.Timestamp,
    end: str | pd.Timestamp,
    variables: list[str],
    cache_dir: str | Path,
) -> None:
    """Cache hourly MRMS in `bbox` for every UTC day touching [start, end].

    dataset_id: a dynamical.org MRMS dataset, e.g. "noaa-mrms-conus-analysis-hourly".
    bbox: (west, south, east, north) in degrees; every native pixel whose center is
        inside is kept. Fixed per cache_dir.
    variables: dataset variables to cache, e.g. ["precipitation_surface"].

    Only missing (variable, day) files are downloaded; days with fewer than 24 hours
    in the archive are skipped.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end < start:
        raise ValueError("end must not be before start")
    todo = _cache.missing_days(
        cache_dir, PRODUCT, variables, _cache.utc_days(start, end)
    )
    print(f"mrms: {sum(map(len, todo.values()))} day file(s) to download")
    if not any(todo.values()):
        return
    west, south, east, north = bbox
    ds = dynamical_catalog.open(dataset_id, chunks=None)
    lat, lon = ds["latitude"].values, ds["longitude"].values
    iy = np.flatnonzero((lat >= south) & (lat <= north))
    ix = np.flatnonzero((lon >= west) & (lon <= east))
    if iy.size == 0 or ix.size == 0:
        raise ValueError("bbox does not overlap the MRMS grid")
    box = dict(
        latitude=slice(iy.min(), iy.max() + 1), longitude=slice(ix.min(), ix.max() + 1)
    )
    _check_cached_box(cache_dir, lat[box["latitude"]], lon[box["longitude"]])
    for var, missing in todo.items():
        if not missing:
            continue
        # Read one upstream time chunk (~27 days) at a time: fetches each chunk once without
        # holding a whole summer in memory.
        chunk_hours = ds[var].encoding["preferred_chunks"]["time"]
        chunk_of = ds["time"].to_index().searchsorted(missing) // chunk_hours
        for chunk in np.unique(chunk_of):
            days = [d for d, c in zip(missing, chunk_of) if c == chunk]
            sub = (
                ds[[var]]
                .isel(box)
                .sel(time=slice(days[0], _cache.day_slice(days[-1]).stop))
                .load()
            )
            for day in days:
                day_ds = sub.sel(time=_cache.day_slice(day))
                if day_ds.sizes["time"] < 24:
                    print(
                        f"  skip {var} {day:%Y-%m-%d}: only {day_ds.sizes['time']}/24 hours in the archive yet"
                    )
                    continue
                _cache.write_zarr(
                    day_ds.drop_encoding(),
                    _cache.day_path(cache_dir, PRODUCT, var, day),
                )


def load(
    cache_dir: str | Path,
    start: str | pd.Timestamp,
    end: str | pd.Timestamp,
    variables: list[str],
    grid: xr.Dataset | None = None,
) -> xr.Dataset:
    """Cached MRMS for `time` in [start, end] (UTC) on the native (time, latitude, longitude) grid.

    grid: an HRRR grid from `hrrr.load_grid`. If given, only the pixels covering its cells are
        read, which saves memory when the cache is much wider.

    Reads only local files; raises FileNotFoundError if any are missing.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)

    def crop(day: xr.Dataset) -> xr.Dataset:
        if grid is None:
            return day
        box = {}
        for dim in ("latitude", "longitude"):
            low = float(grid[dim].min()) - constants.MRMS_MARGIN_DEG
            high = float(grid[dim].max()) + constants.MRMS_MARGIN_DEG
            keep = np.flatnonzero((day[dim].values >= low) & (day[dim].values <= high))
            box[dim] = slice(keep.min(), keep.max() + 1)
        return day.isel(box)

    days = _cache.utc_days(start, end)
    ds = _cache.open_days(cache_dir, PRODUCT, variables, days, dim="time", crop=crop)
    return ds.sel(time=slice(start, end)).load()


def regrid_to_grid(mrms: xr.Dataset, grid: xr.Dataset) -> xr.Dataset:
    """Area-average native MRMS pixels onto the cells of a projected x/y grid.

    `grid` needs x, y cell centers and a `spatial_ref` with `crs_wkt` (e.g. an HRRR
    grid from `hrrr.load_grid`). Each cell gets the mean of the pixels whose centers
    fall inside it, ignoring NaN pixels; cells with no valid pixels are NaN. Returns
    (time, y, x) on `grid`. Categorical variables can't be averaged and raise.
    """
    for var in mrms.data_vars:
        if "categorical" in var:
            raise ValueError(
                f"{var} is categorical and can't be averaged; use crop_to_grid instead"
            )
    x, y = grid["x"].values, grid["y"].values
    dx, dy = x[1] - x[0], y[1] - y[0]
    crs = pyproj.CRS.from_wkt(grid["spatial_ref"].attrs["crs_wkt"])
    to_grid = pyproj.Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    lon2d, lat2d = np.meshgrid(mrms["longitude"].values, mrms["latitude"].values)
    px, py = to_grid.transform(lon2d.ravel(), lat2d.ravel())
    ix = np.rint((px - x[0]) / dx).astype(int)
    iy = np.rint((py - y[0]) / dy).astype(int)
    inside = (ix >= 0) & (ix < x.size) & (iy >= 0) & (iy < y.size)
    # Drop pixel rows and columns outside the grid, so a small grid on a wide cache stays cheap.
    inside_2d = inside.reshape(lon2d.shape)
    rows, cols = inside_2d.any(axis=1), inside_2d.any(axis=0)
    mrms = mrms.isel(latitude=rows, longitude=cols)
    kept = np.ix_(rows, cols)
    inside = inside_2d[kept].ravel()
    ix, iy = ix.reshape(lon2d.shape)[kept].ravel(), iy.reshape(lon2d.shape)[kept].ravel()
    pixels = np.flatnonzero(inside)
    # Sparse (n_pixels, n_cells) matrix: 1 where a pixel falls in a cell.
    weights = scipy.sparse.csr_matrix(
        (np.ones(pixels.size), (pixels, iy[inside] * x.size + ix[inside])),
        shape=(inside.size, y.size * x.size),
    )

    out = {}
    for var, da in mrms.data_vars.items():
        values = da.transpose("time", "latitude", "longitude").values.reshape(
            da.sizes["time"], -1
        )
        valid = ~np.isnan(values)
        sums = weights.T.dot(np.where(valid, values, 0).T).T
        counts = weights.T.dot(valid.T.astype(float)).T
        with np.errstate(invalid="ignore", divide="ignore"):
            mean = np.where(counts > 0, sums / counts, np.nan)
        out[var] = xr.DataArray(
            mean.reshape(da.sizes["time"], y.size, x.size).astype("float32"),
            dims=("time", "y", "x"),
            attrs={
                **da.attrs,
                "regridding": "mean of MRMS 0.01 deg pixels within each grid cell",
            },
        )
    regridded = xr.Dataset(out, coords={"time": mrms["time"], **grid.coords})
    regridded.attrs = {**mrms.attrs, **grid.attrs}
    return regridded


def crop_to_grid(
    mrms: xr.Dataset, grid: xr.Dataset, margin_lat_deg: float, margin_lon_deg: float
) -> xr.Dataset:
    """Native pixels within `grid`'s cell-center lat/lon range, padded by the margins.

    For full cover of the cells, pad by at least half a cell diagonal plus a pixel
    (for 3 km HRRR cells in Vermont, ~0.03 deg lat and ~0.04 deg lon).
    """
    lat, lon = grid["latitude"], grid["longitude"]
    return mrms.where(
        (mrms.latitude >= float(lat.min()) - margin_lat_deg)
        & (mrms.latitude <= float(lat.max()) + margin_lat_deg)
        & (mrms.longitude >= float(lon.min()) - margin_lon_deg)
        & (mrms.longitude <= float(lon.max()) + margin_lon_deg),
        drop=True,
    )


def rate_to_hourly_mm(da: xr.DataArray) -> xr.DataArray:
    """MRMS precipitation rate (mm/s, averaged over the hour) -> mm in the hour ending at `time`."""
    return (da * SECONDS_PER_HOUR).assign_attrs(units="mm")
