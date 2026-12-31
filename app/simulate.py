"""Simulated storms for one HRRR run, from any model version that covers the whole basin."""

import numpy as np
import pandas as pd
import xarray as xr
from scipy.special import ndtr

import model_config
from ingestion import constants
from models.basin_model import BasinModel

N_STORMS = 1000
# HRRR cells mapped around the basin. v3.3's storm features look up to 30 cells away and were fitted
# with 40 cells of HRRR around the basin, so a wider margin would run out of HRRR.
MARGIN_CELLS = 10


def map_cells(model: BasinModel) -> tuple[np.ndarray, np.ndarray]:
    """Centres (x, y) of every cell on the map: the basin's cells, in the order of model.cells, then
    the others in the box MARGIN_CELLS around them."""
    step = constants.HRRR_CELL_SIZE_M
    bx, by = model.cells.x.values, model.cells.y.values
    axes = [
        v.min() + step * np.arange(-MARGIN_CELLS, np.rint(np.ptp(v) / step) + MARGIN_CELLS + 1)
        for v in (bx, by)
    ]
    x, y = (a.ravel() for a in np.meshgrid(*axes))
    in_basin = (np.hypot(x[:, None] - bx, y[:, None] - by) < 1).any(1)
    return np.concatenate([bx, x[~in_basin]]), np.concatenate([by, y[~in_basin]])


def simulate(
    model: BasinModel, params: dict, run: xr.Dataset, leads: range, cells: np.ndarray,
    storms=range(N_STORMS),
) -> np.ndarray:
    """Hourly rain (storms, leads, cells) in mm for one HRRR run on (lead_time, y, x), padded by at
    least model_config.BUFFER_CELLS.

    model and params come from app.model.load. cells: which of map_cells to return. storms: which of
    the N_STORMS to return. A storm is the same whatever cells, leads or other storms are asked for:
    the basin's random numbers come first and always cover the whole basin from lead 1, and cells
    outside it only add to them. The model wasn't fitted or tested outside the basin.
    """
    storms = np.asarray(storms)
    n_basin = len(model.cells)
    x, y = map_cells(model)
    if cells.max() < n_basin:
        x, y = x[:n_basin], y[:n_basin]
    n_cells = len(x)
    km = np.hypot(x[:, None] - x, y[:, None] - y) / 1000
    chol = np.linalg.cholesky(model.correlation(km))
    n_draws = params["param_" + model.parameters[0]].shape[1]
    draw = ((storms + 0.5) * n_draws / N_STORMS).astype(int)
    init_hour = int(pd.Timestamp(run.init_time.values).timestamp() // 3600)

    out = np.empty((len(storms), len(leads), len(cells)), np.float32)
    field = None
    for h in range(1, leads[-1] + 1):
        rng = np.random.default_rng([model_config.SEED, init_hour, h])
        # Independent normals for the latent field and the two cell offsets, (storms, cells) each
        normals = [rng.standard_normal((N_STORMS, n_basin))[storms]]
        normals += list(rng.standard_normal((2, N_STORMS, n_basin))[:, storms])
        if n_cells > n_basin:
            outside = np.stack([
                np.random.default_rng([model_config.SEED, init_hour, h, s])
                .standard_normal((3, n_cells - n_basin))
                for s in storms
            ], 1)
            normals = [np.concatenate(pair, 1) for pair in zip(normals, outside)]
        z_field, *z_offsets = normals
        # chol is lower triangular, so the basin's field doesn't depend on the cells outside
        noise = z_field @ chol.T
        field = noise if field is None else model.rho * field + np.sqrt(1 - model.rho**2) * noise
        if h not in leads:
            continue

        p = {k: params[f"param_{k}"][h - 1][draw].astype(float) for k in model.parameters}
        p.update({k: v[..., cells] for k, v in model.cell_offsets(p, *z_offsets).items()})
        at = run.sel(lead_time=pd.Timedelta(hours=h)).expand_dims("init_time")
        F = model.predictors(at, x[cells], y[cells])[0].astype(float)
        # Rain is checked over the whole grid, since predictors can look at the cells around
        if at[constants.HRRR_VARS[0]].isnull().any() or not np.isfinite(F).all():
            raise ValueError(f"The HRRR run has missing values at lead hour {h}")
        scale = params["mean"][h - 1], params["sd"][h - 1]
        out[:, h - leads[0]] = model.rain(p, F, scale, ndtr(field[:, cells]))
    return out
