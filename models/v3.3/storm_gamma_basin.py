import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import ndtr

import model_config
from ingestion import constants
from models.base_model import FlatData, PrecipitationForecastModel

# Load v3.2 by path (its directory name isn't a valid package name) for its Stan program and copula
_v32 = type(PrecipitationForecastModel.from_version("v3.2"))
_v31 = _v32.__mro__[1]
_v31_module = sys.modules[_v31.__module__]
_near_rain = sys.modules[_v31.__mro__[2].__module__]._near_rain
AMOUNT, MOISTURE = _v31_module.AMOUNT, _v31_module.MOISTURE
NEAR_RAIN, STORM = _v31_module.NEAR_RAIN, _v31_module.STORM
# Order of the predictors in the saved inputs and scaling
PREDICTORS = [AMOUNT, MOISTURE, NEAR_RAIN, *STORM]

WATERSHED = "winooski_river_basin"
CELLS_FILE = Path(__file__).with_name("cells.csv")
FIT_FRACTION = 0.25  # share of the basin's cells that are fitted
# Pairs of cells are grouped by these distances when the copula is tuned
DISTANCE_BANDS_KM = np.r_[0, 7.5, np.arange(12.5, 80, 7.5), 200]


def load_cells() -> pd.DataFrame:
    """Every HRRR cell touching the basin. height_m is HRRR's terrain height, share is how much of
    the cell is in the basin, inside is whether its centre is, and fitted marks the cells fitted."""
    return pd.read_csv(CELLS_FILE, float_precision="round_trip")


def select_cells(cells: pd.DataFrame, seed: int = model_config.SEED) -> np.ndarray:
    """Pick FIT_FRACTION of the cells with the local pivotal method (Grafstrom, Lundstrom and
    Schelin 2012). Every cell is equally likely, and neighbours in location and terrain height
    rarely both get picked. No rainfall data is used. cells.csv holds the result for the cells
    inside the basin."""
    n = math.ceil(FIT_FRACTION * len(cells))
    # One scale for both map directions, so distances aren't stretched
    s = np.sqrt((cells.x.var() + cells.y.var()) / 2)
    at = np.column_stack([cells.x / s, cells.y / s, cells.height_m / cells.height_m.std()])
    dist = np.sqrt(((at[:, None] - at[None]) ** 2).sum(-1))
    np.fill_diagonal(dist, np.inf)
    p, rng, eps = np.full(len(cells), n / len(cells)), np.random.default_rng(seed), 1e-9

    def nearest(i):
        return rng.choice(np.flatnonzero(dist[i] <= dist[i].min() + 1e-12))

    # Pairs of mutual nearest neighbours compete until every cell is in or out
    while (left := np.flatnonzero((p > eps) & (p < 1 - eps))).size > 1:
        i = rng.choice(left)
        j = nearest(i)
        if dist[j].min() < dist[j, i] - 1e-12:
            continue
        a, b = p[i], p[j]
        total = a + b
        if total < 1:
            p[i], p[j] = (0, total) if rng.random() < b / total else (total, 0)
        else:
            p[i], p[j] = (1, total - 1) if rng.random() < (1 - b) / (2 - total) else (total - 1, 1)
        for k in (i, j):
            if p[k] < eps or p[k] > 1 - eps:
                p[k] = round(p[k])
                dist[k] = dist[:, k] = np.inf
    return p > 0.5


def _features(fields, iy, ix, row, col) -> dict:
    """Storm features and distance to rain at the cells (iy[row], ix[col]) of each field."""
    shape = (len(fields), len(iy), len(ix))
    out = {k: v.reshape(shape)[:, row, col]
           for k, v in _v31_module.storm_features(fields, iy, ix).items()}
    out[NEAR_RAIN] = np.log1p(_near_rain(fields))[:, iy[0] + row, ix[0] + col]
    return out


class ModelV33(_v32):
    """v3.2 over the whole Winooski River basin instead of the 5 x 5 block at Ranch Brook.

    A quarter of the basin's cells are fitted. The rest use the same coefficients, with a random
    cell offset in each draw. The copula is retuned for the longer distances.
    """

    fits_from = None  # refitted, unlike v3.2

    def __init__(self):
        super().__init__()
        self.cells = load_cells()
        self.fitted = np.flatnonzero(self.cells.fitted)

    # Data. Rows are ordered by hour then cell

    @staticmethod
    def inputs_path(h: int, year: int) -> Path:
        return constants.cache_dir(WATERSHED) / "derived" / f"v33_lead{h:02d}_{year}.npz"

    def make_inputs(self, h: int, window) -> dict:
        """Predictors and observations (runs, cells) at one lead for one window of time."""
        target = model_config.TARGET_WATERSHED
        model_config.TARGET_WATERSHED = WATERSHED
        try:
            # Every lead, so the same runs are kept as for v3.1
            X, y = PrecipitationForecastModel.load_data(self, [window])
        finally:
            model_config.TARGET_WATERSHED = target
        X = X.sel(lead_time=np.timedelta64(h, "h"))
        fields = np.nan_to_num(X[AMOUNT].transpose("init_time", "y", "x").values).astype(np.float32)
        gy = np.abs(X.y.values[:, None] - self.cells.y.values).argmin(0)
        gx = np.abs(X.x.values[:, None] - self.cells.x.values).argmin(0)
        assert np.abs(X.y.values[gy] - self.cells.y).max() < 1
        assert np.abs(X.x.values[gx] - self.cells.x).max() < 1
        iy, ix = list(range(gy.min(), gy.max() + 1)), list(range(gx.min(), gx.max() + 1))
        parts = np.array_split(fields, min(24, len(fields)))
        # Threads, since other processes can't import this file by name
        with ThreadPoolExecutor(4) as pool:
            done = list(pool.map(_features, parts, *(
                [v] * len(parts) for v in (iy, ix, gy - gy.min(), gx - gx.min()))))
        out = {k: np.concatenate([d[k] for d in done]).astype(np.float32) for k in done[0]}
        out[AMOUNT] = fields[:, gy, gx]
        out[MOISTURE] = X[MOISTURE].transpose("init_time", "y", "x").values[:, gy, gx]
        out["valid"] = X.init_time.values + np.timedelta64(h, "h")
        obs = y["precipitation_surface"].transpose("time", "y", "x")
        out["obs"] = obs.sel(time=out["valid"]).values[:, gy, gx]
        assert all(np.isfinite(v).all() for k, v in out.items() if k != "valid")
        return out

    def inputs(self, h: int, windows, cells=None):
        """Predictors (runs, cells, PREDICTORS), observed mm and valid times, cached by summer."""
        cells = np.arange(len(self.cells)) if cells is None else cells
        F, Y, valid = [], [], []
        for window in windows:
            path = self.inputs_path(h, window[0].year)
            if not path.exists():
                path.parent.mkdir(exist_ok=True)
                np.savez(path, **self.make_inputs(h, window))
            with np.load(path) as d:
                F.append(np.stack([d[k][:, cells] for k in PREDICTORS], -1))
                Y.append(d["obs"][:, cells])
                valid.append(d["valid"])
        return np.concatenate(F).astype(float), np.concatenate(Y).astype(float), np.concatenate(valid)

    @staticmethod
    def scaling(F) -> tuple:
        """Mean and sd of each predictor. HRRR's amount stays in mm."""
        mean, sd = F.mean((0, 1)), F.std((0, 1))
        mean[0], sd[0] = 0, 1
        return mean, sd

    def stan_data(self, F, Y, scale) -> dict:
        n, n_cells, k = F.shape
        base = dict(N=n * n_cells, X=((F - scale[0]) / scale[1]).reshape(-1, k), Y=Y.ravel(),
                    N_lead=1, lead_idx=np.ones(n * n_cells, int), N_cell=n_cells,
                    cell_idx=np.tile(np.arange(n_cells), n) + 1)
        flat = FlatData(base, PREDICTORS, None, None, None, None, None)
        # One chunk. Stan copies the row lists for every chunk, about 10x slower on this many rows
        return dict(self.model_inputs(flat, use_likelihood=True), grainsize=base["N"])

    # Forecasts

    @staticmethod
    def new_offsets(params: dict, z_hurdle, z_amount) -> tuple:
        """Offsets for cells that weren't fitted, from the spread the fitted cells' offsets
        follow. z_hurdle and z_amount are standard normals (draws, cells)."""
        rho = params["rho_cell"]
        return (params["tau_hurdle"] * z_hurdle,
                params["tau_amount"] * (rho * z_hurdle + np.sqrt(1 - rho**2) * z_amount))

    def simulate_alone(self, params, data, rng) -> np.ndarray:
        """Draws without the copula, enough for scores of single cells and hours."""
        return _v31.simulate(self, params, data, rng)

    def set_dependence(self, path: Path) -> None:
        d = json.loads(path.read_text())
        self.range_km, self.power, self.rho = d["range_km"], d["power"], d["rho"]

    def fit_dependence(self, windows, params_by_lead: dict, scales: dict, n_draws: int = 20) -> dict:
        """Retune v3.2's copula on the fitted cells, so the training draws correlate like the
        observations. L and a match the correlation by distance at SPACE_LEADS_H, then rho the
        average correlation from one hour to the next."""
        km = self.cells[["y", "x"]].values[self.fitted] / 1000
        dist = np.hypot(*(km[:, None] - km[None]).transpose(2, 0, 1))
        pairs = np.triu_indices(len(dist), 1)
        band = np.digitize(dist[pairs], DISTANCE_BANDS_KM) - 1
        quantile = sys.modules[_v32.__module__].quantile
        space_leads = sys.modules[_v32.__module__].SPACE_LEADS_H

        def prepare(h):
            F, Y, _ = self.inputs(h, windows, self.fitted)
            params = params_by_lead[h]
            pick = np.linspace(0, len(params["tau_hurdle"]) - 1, n_draws).astype(int)
            marginals = self._marginals(params, self.stan_data(F, Y, scales[h]), pick)
            z = np.random.default_rng(h).standard_normal((n_draws, *Y.shape), dtype=np.float32)
            return Y, [m.astype(np.float32) for m in marginals], z

        def amounts(field, marginals):
            u = ndtr(field.reshape(n_draws, -1).astype(float))
            return quantile(u, *marginals).reshape(field.shape)

        def by_distance(values):
            """Correlation of log1p amounts by distance, over hours with rain at any fitted cell."""
            wet = model_config.RAIN_THRESHOLD_MM
            c = [np.corrcoef(np.log1p(v[(v >= wet).any(1)]).T)[pairs] for v in values]
            return np.bincount(band, np.mean(c, 0)) / np.bincount(band)

        with ThreadPoolExecutor(6) as pool:
            leads = dict(zip(params_by_lead, pool.map(prepare, params_by_lead)))
            observed = np.array([by_distance(leads[h][0][None]) for h in space_leads])

            def misfit(x):
                kernel = np.exp(-(dist / np.exp(x[0])) ** (2 / (1 + np.exp(-x[1]))))
                chol = np.linalg.cholesky(kernel + 1e-6 * np.eye(len(dist))).astype(np.float32)
                drawn = pool.map(lambda h: by_distance(amounts(leads[h][2] @ chol.T, leads[h][1])),
                                 space_leads)
                return ((np.array(list(drawn)) - observed) ** 2).mean()

            best = minimize(misfit, [np.log(47), 0.26], method="Nelder-Mead",
                            options=dict(maxfev=30, xatol=0.02, fatol=1e-6)).x
            range_km = round(float(np.exp(best[0])), 1)
            power = round(float(2 / (1 + np.exp(-best[1]))), 2)
            chol = np.linalg.cholesky(np.exp(-(dist / range_km) ** power)).astype(np.float32)
            noise = {h: leads[h][2] @ chol.T for h in leads}

            def paths(rho):
                fields, last = {}, None
                for h, z in noise.items():
                    last = z if last is None else (
                        np.float32(rho) * last + np.float32(np.sqrt(1 - rho**2)) * z)
                    fields[h] = last
                return dict(zip(fields, pool.map(
                    lambda h: np.log1p(amounts(fields[h], leads[h][1])), fields)))

            def lag(v, k):
                return float(np.mean(list(pool.map(
                    lambda h: np.corrcoef(v[h].ravel(), v[h + k].ravel())[0, 1],
                    [h for h in v if h + k in v]))))

            logged = {h: np.log1p(leads[h][0]) for h in leads}
            target, lo, hi = lag(logged, 1), 0.0, 0.99
            for _ in range(8):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if lag(paths(mid), 1) < target else (lo, mid)
            rho = round((lo + hi) / 2, 3)
            linked = paths(rho)
            lags = [{"lag_h": k, "observed": round(lag(logged, k), 3), "draws": round(lag(linked, k), 3)}
                    for k in (1, 2, 3, 6)]
        return {"range_km": range_km, "power": power, "rho": rho, "lag_correlation": lags}
