"""NOAA HRRR forecasts from dynamical.org (Icechunk/Zarr, CC-BY-4.0).

Attribution: "NOAA NWS NCEP HRRR data processed by dynamical.org from NOAA Open Data
Dissemination archives."

Cache layout under `cache_dir`:
    hrrr_grid.zarr                              static HRRR grid around the polygon
    forecast/<variable>/<YYYY-MM-DD>.zarr       the 24 runs initialized that UTC day

Every HRRR (init, lead) is stored upstream as one CONUS-wide chunk, so download time
doesn't depend on how many cells are kept. A wide grid (`cache_buffer_cells` around
the polygon) is therefore cached once and cropped to any smaller buffer at load time.
"""

import functools
from pathlib import Path

import dynamical_catalog
import geopandas as gpd
import numpy as np
import pandas as pd
import pyproj
import xarray as xr

from . import _cache

PRODUCT = "forecast"
GRID_FILE = "hrrr_grid.zarr"
ONE_HOUR = pd.Timedelta(hours=1)


def _polygon_window(ds: xr.Dataset, polygon: gpd.GeoDataFrame, buffer_cells: int):
    """x/y index slices for the cells touching `polygon`'s bounds, padded by `buffer_cells`."""
    crs = pyproj.CRS.from_wkt(ds["spatial_ref"].attrs["crs_wkt"])
    minx, miny, maxx, maxy = polygon.to_crs(crs).total_bounds
    x, y = ds["x"].values, ds["y"].values
    half_x, half_y = abs(x[1] - x[0]) / 2, abs(y[1] - y[0]) / 2
    # A cell touches the bounding box if its center is within half a cell of it.
    ix = np.flatnonzero((x >= minx - half_x) & (x <= maxx + half_x))
    iy = np.flatnonzero((y >= miny - half_y) & (y <= maxy + half_y))
    if ix.size == 0 or iy.size == 0:
        raise ValueError("Polygon does not overlap the HRRR grid")
    xs = slice(
        max(ix.min() - buffer_cells, 0), min(ix.max() + buffer_cells + 1, x.size)
    )
    ys = slice(
        max(iy.min() - buffer_cells, 0), min(iy.max() + buffer_cells + 1, y.size)
    )
    return xs, ys


def _crop_to_buffer(ds: xr.Dataset, grid_attrs: dict, buffer_cells: int) -> xr.Dataset:
    """Crop a cache-wide dataset to the polygon's cells + `buffer_cells`."""
    limit = grid_attrs["cache_buffer_cells"]
    if not 0 <= buffer_cells <= limit:
        raise ValueError(
            f"buffer_cells must be between 0 and {limit} (the cached buffer)"
        )
    (x0, x1), (y0, y1) = grid_attrs["core_x"], grid_attrs["core_y"]
    return ds.isel(
        x=slice(max(x0 - buffer_cells, 0), x1 + buffer_cells),
        y=slice(max(y0 - buffer_cells, 0), y1 + buffer_cells),
    )


def _grid_attrs(cache_dir) -> dict:
    path = Path(cache_dir) / GRID_FILE
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run hrrr.download_forecasts first")
    return dict(_cache.open_zarr(path).attrs)


def _forecast_days(start: pd.Timestamp, end: pd.Timestamp, max_lead: pd.Timedelta):
    """UTC days of runs with any valid time in [start, end]."""
    return _cache.utc_days(start - max_lead, end)


def _max_lead_hours(ds: xr.Dataset) -> int:
    return int(pd.Timedelta(ds["lead_time"].values.max()) / ONE_HOUR)


def _ensure_grid(
    open_ds, dataset_id: str, polygon, cache_dir, cache_buffer_cells: int
) -> dict:
    """Write the static cache-wide grid once; return its attrs.

    `open_ds()` returns the remote dataset; it's only called if the grid must be written.
    """
    path = Path(cache_dir) / GRID_FILE
    if path.exists():
        attrs = _grid_attrs(cache_dir)
        if attrs["cache_buffer_cells"] != cache_buffer_cells:
            raise ValueError(
                f"{cache_dir} was cached with cache_buffer_cells={attrs['cache_buffer_cells']}, "
                f"not {cache_buffer_cells}; use that value or a new cache_dir"
            )
        if attrs["dataset_id"] != dataset_id:
            raise ValueError(
                f"{cache_dir} holds {attrs['dataset_id']}, not {dataset_id}"
            )
        return attrs

    ds = open_ds()
    max_lead_hours = _max_lead_hours(ds)
    xs, ys = _polygon_window(ds, polygon, cache_buffer_cells)
    core_x, core_y = _polygon_window(ds, polygon, 0)
    grid = ds[["latitude", "longitude", "spatial_ref"]].isel(x=xs, y=ys).load()
    grid = grid.set_coords(["latitude", "longitude", "spatial_ref"]).drop_encoding()
    grid.attrs = {
        "dataset_id": dataset_id,
        "max_lead_hours": max_lead_hours,
        "cache_buffer_cells": cache_buffer_cells,
        # Where the polygon's own cells sit inside the cached grid.
        "core_x": [int(core_x.start - xs.start), int(core_x.stop - xs.start)],
        "core_y": [int(core_y.start - ys.start), int(core_y.stop - ys.start)],
    }
    _cache.write_zarr(grid, path)
    return grid.attrs


def download_forecasts(
    dataset_id: str,
    polygon: gpd.GeoDataFrame,
    start: str | pd.Timestamp,
    end: str | pd.Timestamp,
    variables: list[str],
    cache_dir: str | Path,
    cache_buffer_cells: int,
) -> None:
    """Cache every HRRR run with a valid time in [start, end] (UTC) around `polygon`.

    dataset_id: a dynamical.org HRRR forecast dataset, e.g. "noaa-hrrr-forecast-18-hour-virtual".
    variables: dataset variables to cache, e.g. ["total_precipitation_surface"].
    cache_dir: one directory per region; holds the grid and the day files.
    cache_buffer_cells: cells cached around the polygon. Fixed per cache_dir; loads
        can use any buffer up to this.

    Runs are initialized from (start - max lead) to end, so every hour in the window
    has every lead. Only missing (variable, day) files are downloaded, so call this
    once per event window, in any order, and add variables later.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if end < start:
        raise ValueError("end must not be before start")
    open_ds = functools.cache(lambda: dynamical_catalog.open(dataset_id, chunks=None))
    attrs = _ensure_grid(open_ds, dataset_id, polygon, cache_dir, cache_buffer_cells)
    days = _forecast_days(start, end, attrs["max_lead_hours"] * ONE_HOUR)
    todo = _cache.missing_days(cache_dir, PRODUCT, variables, days)
    n_todo = sum(map(len, todo.values()))
    print(f"hrrr {PRODUCT}: {n_todo} day file(s) to download")
    if not n_todo:
        return
    ds = open_ds()
    xs, ys = _polygon_window(ds, polygon, cache_buffer_cells)
    for var, missing in todo.items():
        for day in missing:
            sub = ds[[var]].isel(x=xs, y=ys).sel(init_time=_cache.day_slice(day))
            if sub.sizes["init_time"] < 24:
                print(
                    f"  skip {var} {day:%Y-%m-%d}: only {sub.sizes['init_time']}/24 runs in the archive yet"
                )
                continue
            sub = sub.load().astype({var: "float32"}).drop_encoding()
            sub.attrs.update(attrs)
            _cache.write_zarr(sub, _cache.day_path(cache_dir, PRODUCT, var, day))


def load_grid(cache_dir: str | Path, buffer_cells: int) -> xr.Dataset:
    """The HRRR grid (x, y, latitude, longitude, spatial_ref): polygon cells + `buffer_cells`."""
    attrs = _grid_attrs(cache_dir)
    grid = _cache.open_zarr(Path(cache_dir) / GRID_FILE).load()
    return _crop_to_buffer(grid, attrs, buffer_cells)


def load_forecasts(
    cache_dir: str | Path,
    start: str | pd.Timestamp,
    end: str | pd.Timestamp,
    variables: list[str],
    buffer_cells: int,
) -> xr.Dataset:
    """Every cached run with a valid time in [start, end] (UTC), on (init_time, lead_time, y, x).

    init_time spans [start - max lead, end]; valid_time = init_time + lead_time.
    Reads only local files; raises FileNotFoundError if any are missing.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    attrs = _grid_attrs(cache_dir)
    max_lead = attrs["max_lead_hours"] * ONE_HOUR
    days = _forecast_days(start, end, max_lead)
    ds = _cache.open_days(
        cache_dir,
        PRODUCT,
        variables,
        days,
        dim="init_time",
        crop=lambda day: _crop_to_buffer(day, attrs, buffer_cells),
    )
    ds = ds.sel(init_time=slice(start - max_lead, end))
    ds.attrs["buffer_cells"] = buffer_cells
    return ds.load()


def load_run(
    cache_dir: str | Path,
    init_time: str | pd.Timestamp,
    variables: list[str],
    buffer_cells: int,
) -> xr.Dataset:
    """The cached run started at `init_time` (UTC), on (lead_time, y, x)."""
    init_time = pd.Timestamp(init_time)
    attrs = _grid_attrs(cache_dir)
    ds = _cache.open_days(
        cache_dir,
        PRODUCT,
        variables,
        _cache.utc_days(init_time, init_time),
        dim="init_time",
        crop=lambda day: _crop_to_buffer(day, attrs, buffer_cells).sel(
            init_time=[init_time]
        ),
    )
    return ds.sel(init_time=init_time).load()


def at_lead(
    da: xr.DataArray,
    lead_hours: int,
    start: str | pd.Timestamp | None = None,
    end: str | pd.Timestamp | None = None,
) -> xr.DataArray:
    """One lead of a forecast DataArray, re-indexed by valid `time` (optionally cut to [start, end])."""
    out = da.sel(lead_time=lead_hours * ONE_HOUR)
    out = out.assign_coords(time=("init_time", out["valid_time"].values))
    out = out.swap_dims(init_time="time").drop_vars("valid_time").sortby("time")
    return out.sel(time=slice(start and pd.Timestamp(start), end and pd.Timestamp(end)))


def forecasts_of(
    da: xr.DataArray, valid_time: str | pd.Timestamp, lead_hours: list[int]
) -> xr.DataArray:
    """Every forecast of one valid time, on a `lead_hour` dim in the order of `lead_hours`."""
    valid_time = pd.Timestamp(valid_time)
    keep = {"x", "y", "latitude", "longitude", "spatial_ref"}
    frames = []
    for k in lead_hours:
        f = da.sel(init_time=valid_time - k * ONE_HOUR, lead_time=k * ONE_HOUR)
        frames.append(f.drop_vars([c for c in f.coords if c not in keep]))
    return xr.concat(frames, dim="lead_hour").assign_coords(lead_hour=lead_hours)


def latlon_bbox(
    grid: xr.Dataset, margin_deg: float
) -> tuple[float, float, float, float]:
    """(west, south, east, north) of the grid's cell centers, padded by `margin_deg`."""
    return (
        float(grid.longitude.min()) - margin_deg,
        float(grid.latitude.min()) - margin_deg,
        float(grid.longitude.max()) + margin_deg,
        float(grid.latitude.max()) + margin_deg,
    )
