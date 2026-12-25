"""Shared helpers for the per-variable, per-UTC-day Zarr caches.

Layout: <cache_dir>/<product>/<variable>/<YYYY-MM-DD>.zarr
"""

import shutil
from pathlib import Path

import pandas as pd
import xarray as xr

ONE_DAY = pd.Timedelta(days=1)
ONE_SECOND = pd.Timedelta(seconds=1)


def utc_days(first: pd.Timestamp, last: pd.Timestamp) -> pd.DatetimeIndex:
    """Every UTC day touched by [first, last]."""
    return pd.date_range(first.floor("D"), last.floor("D"), freq="D")


def day_slice(day: pd.Timestamp) -> slice:
    """Label slice covering one UTC day."""
    return slice(day, day + ONE_DAY - ONE_SECOND)


def day_path(cache_dir: str | Path, product: str, var: str, day: pd.Timestamp) -> Path:
    return Path(cache_dir) / product / var / f"{day:%Y-%m-%d}.zarr"


def missing_days(
    cache_dir, product: str, variables: list[str], days
) -> dict[str, list[pd.Timestamp]]:
    """{variable: [days with no day file yet]}."""
    return {
        var: [d for d in days if not day_path(cache_dir, product, var, d).exists()]
        for var in variables
    }


def write_zarr(ds: xr.Dataset, path: Path) -> None:
    """Write `ds` to `path` via a temp name so only complete stores get the final name."""
    tmp = path.with_name(path.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    ds.to_zarr(tmp, mode="w", consolidated=False)
    tmp.rename(path)
    print(f"  wrote {path}")


def open_zarr(path: Path) -> xr.Dataset:
    return xr.open_zarr(path, consolidated=False, chunks=None)


def open_days(
    cache_dir, product: str, variables: list[str], days, dim: str, crop=lambda ds: ds
) -> xr.Dataset:
    """Concatenate each variable's day files along `dim` and merge the variables.

    `crop` is applied to each day before concatenating, which reads the data into memory.
    Raises FileNotFoundError listing what's missing; nothing is downloaded.
    """
    missing = missing_days(cache_dir, product, variables, days)
    n_missing = sum(map(len, missing.values()))
    if n_missing:
        example = next((v, ds[0]) for v, ds in missing.items() if ds)
        raise FileNotFoundError(
            f"{n_missing} {product} day file(s) not cached in {cache_dir}, "
            f"e.g. {example[0]} {example[1]:%Y-%m-%d}. Download them first."
        )
    per_var = [
        xr.concat(
            [crop(open_zarr(day_path(cache_dir, product, var, d))) for d in days],
            dim=dim,
            data_vars="minimal",
            coords="minimal",
            compat="override",
            combine_attrs="override",
        )
        for var in variables
    ]
    return xr.merge(
        per_var, join="exact", compat="no_conflicts", combine_attrs="override"
    )
