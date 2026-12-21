import hashlib
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr
from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from ingestion import constants
from models.base_model import MODELS_DIR, FlatData, PrecipitationForecastModel

# Load v2.6 by path (its directory name isn't a valid package name) for its data and predictors
_v26 = type(PrecipitationForecastModel.from_version("v2.6"))
_v26_module = sys.modules[_v26.__module__]
neighbourhood_predictors = _v26_module.neighbourhood_predictors
SAME_HOUR = _v26_module.SAME_HOUR
NEARBY_HOURS = _v26_module.NEARBY_HOURS
NEIGHBOURHOOD = _v26_module.NEIGHBOURHOOD
NEAR_RAIN = _v26_module.NEAR_RAIN
AMOUNT = _v26_module.AMOUNT
RADAR_PREDICTOR = _v26_module.RADAR_PREDICTOR
GRAINSIZE = _v26_module.GRAINSIZE

LEAD_TIMES_H = list(model_config.LEAD_TIMES)
# Quick test: short, mid and long leads plus the v2 lead
QUICK_LEAD_TIMES_H = [1, 6, 12, 18]
# Standardized per lead, so each lead's fit doesn't depend on which other leads are fitted
PER_LEAD_STANDARDIZED = NEIGHBOURHOOD + ["precipitable_water_atmosphere"]


def _cache_path(start, end) -> Path:
    """Where load_data caches one window's predictors. The key changes with any setting they
    depend on, so a change makes a new cache instead of reading a stale one."""
    settings = repr((_v26_module.RINGS, _v26_module.NEAR_RAIN_MM, _v26_module.DIST_CAP,
                     LEAD_TIMES_H, model_config.BLOCK_CELLS, model_config.BUFFER_CELLS,
                     model_config.FOCAL_CELL_XY))
    key = hashlib.sha1(settings.encode()).hexdigest()[:8]
    name = f"v3_predictors_{pd.Timestamp(start):%Y%m%d%H}_{pd.Timestamp(end):%Y%m%d%H}_{key}"
    return constants.cache_dir(model_config.TARGET_WATERSHED) / "derived" / name


def _nearby_hours(amount: xr.DataArray, lead_h: int) -> dict:
    """v2.6's nearby-hours predictors at lead_h. amount has dims (init_time, lead_time, y, x).
    Lead 0 has no accumulation and lead 19 isn't fetched, so at 1 h and 18 h only the one
    neighbouring hour that exists is used."""
    have = {int(h) for h in amount.lead_time.values / np.timedelta64(1, "h")}
    preds = []
    for h in (lead_h - 1, lead_h + 1):
        if h < 1 or h not in have:
            continue
        a = amount.sel(lead_time=np.timedelta64(h, "h")).transpose("init_time", "y", "x")
        preds.append(neighbourhood_predictors(a.reset_coords(drop=True)))
    out = {}
    for v in SAME_HOUR:
        vals = [p[v] for p in preds]
        comb = vals[0]
        for other in vals[1:]:
            comb = np.fmin(comb, other) if v == NEAR_RAIN else np.fmax(comb, other)
        out[f"{v}_nearby_hours"] = comb
    return out


class ModelV30(_v26):
    """v2.6 fitted at every lead time, with every parameter (cell offsets included) separate by
    lead, so each lead's posterior is the one a fit at that lead alone would give (as v1.7 did
    for v1.6). The neighbourhood predictors and moisture are standardized, and the QR is done,
    per lead.
    """

    lead_hours = LEAD_TIMES_H

    def restrict_leads(self, hours) -> None:
        # Compute the neighbourhood predictors only at the leads fitted
        self.lead_hours = [h for h in LEAD_TIMES_H if h in set(hours)]
        if not self.lead_hours:
            raise ValueError(f"None of the lead times {list(hours)} h are fitted by this model")

    def restrict_quick(self) -> None:
        self.block_cells = model_config.QUICK_BLOCK_CELLS
        self.restrict_leads(QUICK_LEAD_TIMES_H)

    def transform_parameters(self, X, X_reference):
        X_t = PrecipitationForecastModel.transform_parameters(self, X, X_reference)
        X_t = X_t.assign({AMOUNT: X[AMOUNT]})

        def by_lead(v, stat):
            da = X_reference[v]
            return getattr(da, stat)([d for d in da.dims if d != "lead_time"])

        return X_t.assign({
            v: (X[v] - by_lead(v, "mean")) / by_lead(v, "std") for v in PER_LEAD_STANDARDIZED
        })

    def load_data(self, windows=None, assume_downloaded: bool = True):
        """v2.6's data with the neighbourhood predictors already added, for every lead over the
        BLOCK_CELLS block (observations too). Computing them over the full grid is slow and needs
        the whole grid in memory, so each window's result is cached on disk the first time."""
        windows = model_config.TRAIN_WINDOWS if windows is None else windows
        parts = []
        for start, end in windows:
            path = _cache_path(start, end)
            if not (path / "X.zarr").exists():
                X, y = super().load_data([(start, end)], assume_downloaded)
                full = self.lead_hours, self.block_cells
                self.lead_hours, self.block_cells = LEAD_TIMES_H, model_config.BLOCK_CELLS
                try:
                    X = self._with_predictors(X)
                finally:
                    self.lead_hours, self.block_cells = full
                y = y.sel(y=X.y, x=X.x)
                tmp = path.with_name(path.name + ".tmp")
                shutil.rmtree(tmp, ignore_errors=True)
                X.to_zarr(tmp / "X.zarr", consolidated=False)
                y.to_zarr(tmp / "y.zarr", consolidated=False)
                tmp.rename(path)
            parts.append((xr.open_zarr(path / "X.zarr", consolidated=False),
                          xr.open_zarr(path / "y.zarr", consolidated=False)))
        X = xr.concat([p[0] for p in parts], dim="init_time")
        y = xr.concat([p[1] for p in parts], dim="time")
        return X, y

    def select_forecasts(self, X: Dataset[ForecastVariables]) -> Dataset[ForecastVariables]:
        if NEIGHBOURHOOD[0] not in X:
            return self._with_predictors(X)
        # Cached by load_data: pick the leads and block
        leads = np.array(self.lead_hours, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        return self.filter_block(X.sel(lead_time=leads), self.block_cells).load()

    def _with_predictors(self, X: Dataset[ForecastVariables]) -> Dataset[ForecastVariables]:
        amount = X[AMOUNT].transpose("init_time", "lead_time", "y", "x")
        parts = []
        for h in self.lead_hours:
            Xh = X.sel(lead_time=[np.timedelta64(h, "h")])
            # Over the full grid first, so cells at the block's edge see beyond it
            Xh = Xh.assign(neighbourhood_predictors(Xh[AMOUNT].transpose(..., "y", "x")))
            nearby = _nearby_hours(amount, h)
            Xh = Xh.assign({v: nearby[v].expand_dims(lead_time=Xh.lead_time).transpose(*Xh[AMOUNT].dims)
                             for v in NEARBY_HOURS})
            parts.append(self.filter_block(Xh, self.block_cells))
        return xr.concat(parts, dim="lead_time")

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        data = super().model_inputs(flat, use_likelihood)
        # Thin QR of each lead's rows, scaled so Q's columns have about unit sd
        lead = np.asarray(data["lead_idx"]) - 1
        Z = np.asarray(data["Z"])
        Q = np.empty_like(Z)
        R_inv = np.empty((data["N_lead"], data["J"], data["J"]))
        for l in range(data["N_lead"]):
            rows = lead == l
            q, r = np.linalg.qr(Z[rows])
            s = np.sqrt(rows.sum() - 1)
            Q[rows], R_inv[l] = q * s, np.linalg.inv(r / s)
        # Rows grouped by lead, for the per-lead GLM likelihood
        order = np.argsort(lead, kind="stable")
        wet = np.asarray(data["Y"]) >= data["rain_threshold"]
        wet_order = order[wet[order]]
        return dict(
            data, Q=Q, R_inv=R_inv,
            lead_rows=(order + 1).tolist(), lead_count=np.bincount(lead, minlength=data["N_lead"]).tolist(),
            N_wet=int(wet.sum()), wet_rows=(wet_order + 1).tolist(),
            wet_count=np.bincount(lead[wet], minlength=data["N_lead"]).tolist(),
        )

    def lead_inputs(self, X, X_reference, y, h: int):
        """One lead's forecasts, flattened rows and Stan data, standardized with X_reference."""
        sel = dict(lead_time=[np.timedelta64(h, "h")])
        Xh = X.sel(**sel)
        flat = self.flatten(self.transform_parameters(Xh, X_reference.sel(**sel)), y)
        return Xh, flat, self.model_inputs(flat, use_likelihood=True)

    def fit_lead(self, data: dict, h: int, out_dir: Path, threads_per_chain: int = 1, **kwargs):
        """Fit one lead on its own (the leads share no parameters), saving the CSVs to out_dir.
        A full fit starts its warmup from the quick fit's metric at the nearest quick lead."""
        inits = self.initial_values(data, 4)
        kwargs = dict(dict(chains=4, parallel_chains=4, seed=model_config.SEED + h,
                           show_progress=False), **kwargs)
        quick = MODELS_DIR.parent / "results" / self.model_dir().name / "fit_quick"
        dirs = sorted(quick.glob("lead*"), key=lambda p: abs(int(p.name[4:]) - h))
        if not self.is_quick and dirs:
            found = self.quick_fit_metric(inits[0], dirs[0])
            if found is not None:
                kwargs["metric"], step = found
                kwargs.setdefault("step_size", step)
        shutil.rmtree(out_dir, ignore_errors=True)
        out_dir.mkdir(parents=True)
        t = time.perf_counter()
        fit = self.stan_model().sample(data=data, inits=inits, threads_per_chain=threads_per_chain,
                                       output_dir=str(out_dir), **kwargs)
        return fit, time.perf_counter() - t

    def initial_values(self, data: dict, chains: int) -> list:
        inits = super().initial_values(data, chains)
        rng = np.random.default_rng(model_config.SEED + 1)
        L, C = data["N_lead"], data["N_cell"]
        for init in inits:
            init.update(
                z_hurdle=rng.uniform(-0.2, 0.2, (L, C)).tolist(),
                z_amount=rng.uniform(-0.2, 0.2, (L, C)).tolist(),
                tau_hurdle=rng.uniform(0.05, 0.2, L).tolist(),
                tau_amount=rng.uniform(0.05, 0.2, L).tolist(),
                rho_cell=rng.uniform(-0.2, 0.2, L).tolist(),
            )
        return inits

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        Z = np.asarray(data["Z"])
        n_draws = params["alpha_hurdle"].shape[0]
        out = np.empty((n_draws, len(li)), dtype=np.float32)
        for start in range(0, n_draws, 100):
            d = slice(start, start + 100)

            z_h, z_a = params["z_hurdle"][d][:, li, ci], params["z_amount"][d][:, li, ci]
            rho = params["rho_cell"][d][:, li]
            cell = {
                "hurdle": params["tau_hurdle"][d][:, li] * z_h,
                "amount": params["tau_amount"][d][:, li] * (rho * z_h + np.sqrt(1 - rho**2) * z_a),
            }

            def linear(part):
                w = params[f"weight_{part}"][d][:, li]
                return (
                    params[f"alpha_{part}"][d][:, li]
                    + cell[part]
                    + params[f"coef_{part}"][d][:, li] * np.log1p(w * radar + (1 - w) * hrrr_mm)
                    + np.einsum("nj,dnj->dn", Z, params[f"nbhd_{part}"][d][:, li, :])
                    + np.einsum("nk,dnk->dn", X, params[f"beta_{part}"][d][:, li, :])
                )

            eta = linear("hurdle")
            rain = rng.random(eta.shape) < 1 / (1 + np.exp(-eta))
            log_m = linear("amount")
            m = np.exp(log_m)
            shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
            amount = rng.gamma(shape, m / shape)
            out[d] = np.where(rain, amount, 0.0)
        return out
