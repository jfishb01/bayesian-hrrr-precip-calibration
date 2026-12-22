import hashlib
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from scipy.ndimage import gaussian_filter, label

import model_config
from ingestion import constants, hrrr
from models.base_model import FlatData, PrecipitationForecastModel

# Load v3.0 by path (its directory name isn't a valid package name) for its data and fitting
_v30 = type(PrecipitationForecastModel.from_version("v3.0"))
_v30_module = sys.modules[_v30.__module__]
AMOUNT = _v30_module.AMOUNT
NEAR_RAIN = _v30_module.NEAR_RAIN
RADAR_PREDICTOR = _v30_module.RADAR_PREDICTOR
GRAINSIZE = _v30_module.GRAINSIZE
LEAD_TIMES_H = _v30_module.LEAD_TIMES_H
MOISTURE = "precipitable_water_atmosphere"

# Storms are found MODE-style: blur HRRR, threshold, label connected cells, then measure each
# storm on the raw amounts. The nearest storm within CAP cells is used; none gives zeros.
BLUR_SIGMA = 2  # cells (6 km)
STORM_MM = 0.1
MIN_STORM_CELLS = 3
CAP = 30  # cells (90 km), as v2.6's distance to rain
KERNEL_SCALE = 10  # cells (30 km): e-folding distance of the neighbourhood sum
STORM_SIZE = "storm_size"  # log1p of the equivalent diameter (km)
STORM_INTENSITY = "storm_intensity"  # log1p of the 90th percentile amount in the storm (mm)
STORM_KERNEL = "storm_kernel"  # exp(-d / 30 km) weighted sum of log1p(HRRR) within 90 km
STORM = [STORM_SIZE, STORM_INTENSITY, STORM_KERNEL]
HURDLE_FEATURES = [NEAR_RAIN, STORM_SIZE, STORM_KERNEL]
AMOUNT_FEATURES = [STORM_INTENSITY, STORM_SIZE, STORM_KERNEL]
FEATURES = list(dict.fromkeys(HURDLE_FEATURES + AMOUNT_FEATURES))


def _cache_path(start, end) -> Path:
    """Where load_data caches one window's storm features; the key changes with any setting."""
    settings = repr((BLUR_SIGMA, STORM_MM, MIN_STORM_CELLS, CAP, KERNEL_SCALE, LEAD_TIMES_H,
                     model_config.BLOCK_CELLS, model_config.BUFFER_CELLS,
                     model_config.FOCAL_CELL_XY))
    key = hashlib.sha1(settings.encode()).hexdigest()[:8]
    name = f"v31_storms_{pd.Timestamp(start):%Y%m%d%H}_{pd.Timestamp(end):%Y%m%d%H}_{key}"
    return constants.cache_dir(model_config.TARGET_WATERSHED) / "derived" / name


def storm_features(fields: np.ndarray, iy: list, ix: list) -> dict:
    """Storm features at the block cells (iy, ix) for each field in fields (n, ny, nx), in mm."""
    by, bx = (a.ravel() for a in np.meshgrid(iy, ix, indexing="ij"))
    n, ny, nx = fields.shape
    nc = len(by)
    area, p90 = np.zeros((n, nc), np.float32), np.zeros((n, nc), np.float32)
    eight = np.ones((3, 3), bool)
    for i, a in enumerate(fields):
        lab, _ = label(gaussian_filter(a, BLUR_SIGMA, mode="constant") >= STORM_MM, eight)
        size = np.bincount(lab.ravel())
        size[0] = 0
        lab = np.where((size >= MIN_STORM_CELLS)[lab], lab, 0)
        ys, xs = np.nonzero(lab)
        if len(ys) == 0:
            continue
        ids, ls = np.unique(lab[ys, xs], return_inverse=True)
        k = len(ids)
        cells = np.bincount(ls, minlength=k)
        vals = a[ys, xs]
        # 90th percentile per storm (lower value), from values sorted within each storm
        order = np.lexsort((vals, ls))
        starts = np.concatenate([[0], np.cumsum(cells)[:-1]])
        q90 = vals[order][starts + np.floor(0.9 * (cells - 1)).astype(int)]
        d = np.sqrt((ys[None] - by[:, None]) ** 2 + (xs[None] - bx[:, None]) ** 2)
        dmin = np.full((nc, k), np.inf)
        for c in range(nc):
            np.minimum.at(dmin[c], ls, d[c])
        j = dmin.argmin(1)
        ok = dmin[np.arange(nc), j] <= CAP
        area[i] = np.where(ok, cells[j], 0)
        p90[i] = np.where(ok, q90[j], 0)
    gy, gx = np.mgrid[:ny, :nx]
    d = np.sqrt((gy.ravel()[None] - by[:, None]) ** 2 + (gx.ravel()[None] - bx[:, None]) ** 2)
    W = np.where(d <= CAP, np.exp(-d / KERNEL_SCALE), 0).astype(np.float32)
    kern = np.log1p(fields).reshape(n, -1) @ W.T
    return {STORM_SIZE: np.log1p(2 * np.sqrt(area / np.pi) * 3),  # 3 km cells
            STORM_INTENSITY: np.log1p(p90), STORM_KERNEL: kern}


class ModelV31(_v30):
    """v3.0 with the rings replaced by storm features, each part with its own, and no radar.

    v3.0's 14 ring predictors are correlated and trade off against each other, so their
    per-lead coefficients jump from lead to lead and can't be made smooth in lead, and its radar
    blend is unidentified wherever its coefficient is near 0 (leads 4 and 5 of v3.0's full fit
    have chains split between radar and HRRR). v3.1 describes the nearest HRRR storm instead
    (distance, size, intensity and a 30 km neighbourhood sum), giving each part only the features
    that carry it, and drops the blend.
    """

    def priors(self) -> dict:
        p = super().priors()
        for k in ("prior_coef_mu_hurdle", "prior_coef_sigma_hurdle", "prior_weight_a",
                  "prior_weight_b"):
            p.pop(k)
        jh, ja = len(HURDLE_FEATURES), len(AMOUNT_FEATURES)
        # Storm features overlap, so centred on 0, as v2.6's neighbourhood predictors
        p.update(prior_nbhd_mu_hurdle=[0.0] * jh, prior_nbhd_sigma_hurdle=[1.0] * jh,
                 prior_nbhd_mu_amount=[0.0] * ja, prior_nbhd_sigma_amount=[0.5] * ja)
        return p

    def load_data(self, windows=None, assume_downloaded: bool = True):
        """v3.0's data (all leads, BLOCK_CELLS block) with the storm features instead of the
        rings. Each window's features are cached on disk the first time."""
        windows = model_config.TRAIN_WINDOWS if windows is None else windows
        parts = []
        for start, end in windows:
            X, y = super().load_data([(start, end)], assume_downloaded)
            path = _cache_path(start, end)
            if not (path / "storms.zarr").exists():
                tmp = path.with_name(path.name + ".tmp")
                shutil.rmtree(tmp, ignore_errors=True)
                self._storms(X, start, end).to_zarr(tmp / "storms.zarr", consolidated=False)
                tmp.rename(path)
            storms = xr.open_zarr(path / "storms.zarr", consolidated=False)
            keep = [v for v in X.data_vars if v in (AMOUNT, MOISTURE, NEAR_RAIN)]
            parts.append((X[keep].assign({v: storms[v] for v in STORM}), y))
        return (xr.concat([p[0] for p in parts], dim="init_time"),
                xr.concat([p[1] for p in parts], dim="time"))

    @staticmethod
    def _storms(X, start, end) -> xr.Dataset:
        """Storm features over X's cells, leads and runs, from the full-grid HRRR amounts."""
        cache_dir = constants.cache_dir(model_config.TARGET_WATERSHED)
        raw = hrrr.load_forecasts(cache_dir, start, end, [AMOUNT], model_config.BUFFER_CELLS)[AMOUNT]
        raw = raw.sel(init_time=X.init_time.values)
        iy = [int(np.abs(raw.y.values - v).argmin()) for v in X.y.values]
        ix = [int(np.abs(raw.x.values - v).argmin()) for v in X.x.values]
        template = X[AMOUNT].transpose("init_time", "lead_time", "y", "x")
        out = {v: np.zeros(template.shape, np.float32) for v in STORM}
        for li, lead in enumerate(X.lead_time.values):  # one lead at a time to limit memory
            fields = np.nan_to_num(raw.sel(lead_time=lead).transpose("init_time", "y", "x").values)
            for v, a in storm_features(fields.astype(np.float32), iy, ix).items():
                out[v][:, li] = a.reshape(len(fields), len(iy), len(ix))
        return xr.Dataset({v: template.copy(data=a).transpose(*X[AMOUNT].dims) for v, a in out.items()})

    def select_forecasts(self, X):
        leads = np.array(self.lead_hours, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        return self.filter_block(X.sel(lead_time=leads), self.block_cells).load()

    def transform_parameters(self, X, X_reference):
        # Amount stays in mm (log1p in Stan); features and moisture standardized per lead
        X_t = PrecipitationForecastModel.transform_parameters(self, X, X_reference)
        X_t = X_t.assign({AMOUNT: X[AMOUNT]})

        def by_lead(v, stat):
            da = X_reference[v]
            return getattr(da, stat)([d for d in da.dims if d != "lead_time"])

        return X_t.assign({v: (X[v] - by_lead(v, "mean")) / by_lead(v, "std")
                           for v in FEATURES + [MOISTURE]})

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        cols = {name: i for i, name in enumerate(flat.predictors)}
        X = np.asarray(flat.stan_data["X"])
        lead = np.asarray(flat.stan_data["lead_idx"]) - 1
        n_lead = flat.stan_data["N_lead"]
        data = dict(flat.stan_data, X=X[:, [cols[MOISTURE]]], K=1, hrrr=X[:, cols[AMOUNT]],
                    rain_threshold=model_config.RAIN_THRESHOLD_MM, grainsize=GRAINSIZE,
                    **self.priors(), use_likelihood=int(use_likelihood))
        for tag, names in (("h", HURDLE_FEATURES), ("a", AMOUNT_FEATURES)):
            Z = X[:, [cols[v] for v in names]]
            # Thin QR of each lead's rows, scaled so Q's columns have about unit sd
            Q, R_inv = np.empty_like(Z), np.empty((n_lead, len(names), len(names)))
            for l in range(n_lead):
                rows = lead == l
                q, r = np.linalg.qr(Z[rows])
                s = np.sqrt(rows.sum() - 1)
                Q[rows], R_inv[l] = q * s, np.linalg.inv(r / s)
            data.update({f"J_{tag}": len(names), f"Z_{tag}": Z, f"Q_{tag}": Q, f"R_inv_{tag}": R_inv})
        # Rows grouped by lead, for the per-lead likelihood
        order = np.argsort(lead, kind="stable")
        wet = np.asarray(data["Y"]) >= data["rain_threshold"]
        wet_order = order[wet[order]]
        return dict(
            data, lead_rows=(order + 1).tolist(),
            lead_count=np.bincount(lead, minlength=n_lead).tolist(),
            N_wet=int(wet.sum()), wet_rows=(wet_order + 1).tolist(),
            wet_count=np.bincount(lead[wet], minlength=n_lead).tolist(),
        )

    def initial_values(self, data: dict, chains: int) -> list:
        # Near the data's rain rate and wet-hour mean, so warmup doesn't start orders of magnitude off
        rng = np.random.default_rng(model_config.SEED)
        L, K, C = data["N_lead"], data["K"], data["N_cell"]
        lead = np.asarray(data["lead_idx"]) - 1
        y, h = np.asarray(data["Y"]), np.log1p(np.asarray(data["hrrr"]))
        wet = y >= data["rain_threshold"]
        coef_a = 0.5
        alpha_h, alpha_a = np.zeros(L), np.zeros(L)
        for l in range(L):
            rate = np.clip(wet[lead == l].mean(), 1e-3, 0.5)
            alpha_h[l] = np.log(rate / (1 - rate))
            w = wet & (lead == l)
            alpha_a[l] = np.log(y[w].mean()) - coef_a * h[w].mean()

        def jitter(x):
            return (np.asarray(x) + rng.uniform(-0.2, 0.2, np.shape(x))).tolist()

        def small_offsets(L, C):
            # Must sum to zero within each lead
            x = rng.uniform(-0.03, 0.03, (L, C))
            return (x - x.mean(1, keepdims=True)).tolist()

        return [
            dict(
                alpha_hurdle=jitter(alpha_h), theta_hurdle=jitter(np.zeros((L, data["J_h"]))),
                beta_hurdle=jitter(np.zeros((L, K))),
                alpha_amount=jitter(alpha_a), coef_amount=jitter([coef_a] * L),
                theta_amount=jitter(np.zeros((L, data["J_a"]))), beta_amount=jitter(np.zeros((L, K))),
                spread=list(np.exp(rng.uniform(-0.3, 0.3, L))), power=jitter([0.5] * L),
                cell_h=small_offsets(L, C), cell_a=small_offsets(L, C),
                tau_hurdle=rng.uniform(0.05, 0.2, L).tolist(),
                tau_amount=rng.uniform(0.05, 0.2, L).tolist(),
                rho_cell=rng.uniform(-0.2, 0.2, L).tolist(),
            )
            for _ in range(chains)
        ]

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        hrrr_mm, X = np.asarray(data["hrrr"]), np.asarray(data["X"])
        Z = {"hurdle": np.asarray(data["Z_h"]), "amount": np.asarray(data["Z_a"])}
        n_draws = params["alpha_hurdle"].shape[0]
        out = np.empty((n_draws, len(li)), dtype=np.float32)
        for start in range(0, n_draws, 100):
            d = slice(start, start + 100)
            cell = {"hurdle": params["cell_h"][d][:, li, ci], "amount": params["cell_a"][d][:, li, ci]}

            def linear(part):
                return (params[f"alpha_{part}"][d][:, li] + cell[part]
                        + np.einsum("nj,dnj->dn", Z[part], params[f"nbhd_{part}"][d][:, li, :])
                        + np.einsum("nk,dnk->dn", X, params[f"beta_{part}"][d][:, li, :]))

            eta = linear("hurdle")
            rain = rng.random(eta.shape) < 1 / (1 + np.exp(-eta))
            log_m = linear("amount") + params["coef_amount"][d][:, li] * np.log1p(hrrr_mm)
            m = np.exp(log_m)
            shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
            out[d] = np.where(rain, rng.gamma(shape, m / shape), 0.0)
        return out
