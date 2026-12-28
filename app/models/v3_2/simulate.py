"""Simulated storms for one HRRR run from the basin fits (v3.1's fits linked by v3.2's copula)."""

import sys

import numpy as np
import pandas as pd
import xarray as xr
from scipy.special import expit, ndtr

import model_config
from ingestion import constants
from models.base_model import PrecipitationForecastModel

N_LEADS = 18
N_STORMS = 1000
# HRRR cells mapped around the basin. The storm features look up to 30 cells away and were fitted
# with 40 cells of HRRR around the basin, so a wider margin would run out of HRRR.
MARGIN_CELLS = 10

# Model directory names aren't valid package names, so get their modules by path
_v31 = sys.modules[type(PrecipitationForecastModel.from_version("v3.1")).__module__]
_v32 = sys.modules[type(PrecipitationForecastModel.from_version("v3.2")).__module__]
_near_rain = next(
    vars(sys.modules[c.__module__])["_near_rain"]
    for c in _v31.ModelV31.__mro__
    if "_near_rain" in vars(sys.modules[c.__module__])
)
# Order of the predictors in the fits' saved mean and sd
PREDICTORS = [_v31.AMOUNT, _v31.MOISTURE, _v31.NEAR_RAIN, *_v31.STORM]


def map_cells(params: dict) -> tuple[np.ndarray, np.ndarray]:
    """Centres (x, y) of every cell on the map: the basin's cells, in the order of
    params["cell_x"], then the others in the box MARGIN_CELLS around them."""
    step = constants.HRRR_CELL_SIZE_M
    bx, by = params["cell_x"], params["cell_y"]
    axes = [
        v.min() + step * np.arange(-MARGIN_CELLS, np.rint(np.ptp(v) / step) + MARGIN_CELLS + 1)
        for v in (bx, by)
    ]
    x, y = (a.ravel() for a in np.meshgrid(*axes))
    in_basin = (np.hypot(x[:, None] - bx, y[:, None] - by) < 1).any(1)
    return np.concatenate([bx, x[~in_basin]]), np.concatenate([by, y[~in_basin]])


def predictors(run: xr.Dataset, lead: int, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The model's predictors (cells, PREDICTORS) at the cells centred on x, y for one lead hour.

    run: one HRRR run on (lead_time, y, x), padded by at least model_config.BUFFER_CELLS.
    """
    at = run.sel(lead_time=pd.Timedelta(hours=lead)).transpose("y", "x")
    row = np.abs(at.y.values[:, None] - y).argmin(0)
    col = np.abs(at.x.values[:, None] - x).argmin(0)
    if max(np.abs(at.y.values[row] - y).max(), np.abs(at.x.values[col] - x).max()) > 1:
        raise ValueError("The HRRR run doesn't cover the watershed's cells")
    amount = at[_v31.AMOUNT].values.astype(np.float32)
    moisture = at[_v31.MOISTURE].values
    if np.isnan(amount).any() or np.isnan(moisture[row, col]).any():
        raise ValueError(f"The HRRR run has missing values at lead hour {lead}")
    rows, cols = list(range(row.min(), row.max() + 1)), list(range(col.min(), col.max() + 1))
    storm = _v31.storm_features(amount[None], rows, cols)
    box = np.ravel_multi_index((row - row.min(), col - col.min()), (len(rows), len(cols)))
    out = {name: values.reshape(-1)[box] for name, values in storm.items()}
    out[_v31.AMOUNT] = amount[row, col]
    out[_v31.MOISTURE] = moisture[row, col]
    out[_v31.NEAR_RAIN] = np.log1p(_near_rain(amount[None]))[0, row, col]
    return np.stack([out[name] for name in PREDICTORS], -1).astype(float)


def simulate(
    run: xr.Dataset, leads: range, cells: np.ndarray, params: dict, storms=range(N_STORMS)
) -> np.ndarray:
    """Hourly rain (storms, leads, cells) in mm for one HRRR run.

    cells: which of map_cells to return. storms: which of the N_STORMS to return. A storm is the
    same whatever cells, leads or other storms are asked for: the basin's random numbers come
    first and always cover the whole basin from lead 1, and cells outside it only add to them.
    The model wasn't fitted or tested outside the basin.
    """
    storms = np.asarray(storms)
    n_basin, fitted = len(params["cell_x"]), np.flatnonzero(params["cell_fitted"])
    x, y = map_cells(params)
    if cells.max() < n_basin:
        x, y = x[:n_basin], y[:n_basin]
    n_cells = len(x)
    km = np.hypot(x[:, None] - x, y[:, None] - y) / 1000
    chol = np.linalg.cholesky(np.exp(-((km / params["range_km"]) ** params["power_kernel"])))
    rho = params["rho"]
    n_draws = params["alpha_hurdle"].shape[1]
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
        z_field, a, b = normals
        # chol is lower triangular, so the basin's field doesn't depend on the cells outside
        noise = z_field @ chol.T
        field = noise if field is None else rho * field + np.sqrt(1 - rho**2) * noise
        if h not in leads:
            continue

        def p(name):
            return params[name][h - 1][draw].astype(float)  # (storms, size of the parameter)

        # Cells that weren't fitted get a random offset with the fitted cells' spread
        cell_hurdle = p("tau_hurdle") * a
        cell_amount = p("tau_amount") * (
            p("rho_cell") * a + np.sqrt(1 - p("rho_cell") ** 2) * b
        )
        cell_hurdle[:, fitted], cell_amount[:, fitted] = p("cell_hurdle"), p("cell_amount")

        raw = predictors(run, h, x[cells], y[cells])
        z = dict(zip(PREDICTORS, ((raw - params["mean"][h - 1]) / params["sd"][h - 1]).T))
        features = {
            "hurdle": np.stack([z[v] for v in _v31.HURDLE_FEATURES]),
            "amount": np.stack([z[v] for v in _v31.AMOUNT_FEATURES]),
        }

        def linear(part, offsets):
            return (p(f"alpha_{part}") + offsets[:, cells] + p(f"nbhd_{part}") @ features[part]
                    + p(f"beta_{part}") * z[_v31.MOISTURE])

        p_rain = expit(linear("hurdle", cell_hurdle))
        hrrr_mm = raw[:, PREDICTORS.index(_v31.AMOUNT)]
        log_mean = linear("amount", cell_amount) + p("coef_amount") * np.log1p(hrrr_mm)
        shape = np.exp((2 - 2 * p("power")) * log_mean) / p("spread") ** 2
        out[:, h - leads[0]] = _v32.quantile(
            ndtr(field[:, cells]), p_rain, shape, np.exp(log_mean) / shape
        )
    return out
