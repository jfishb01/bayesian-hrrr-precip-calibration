import numpy as np
import xarray as xr
from scipy.ndimage import distance_transform_edt, maximum_filter, uniform_filter
from scipy.special import gammaincinv, ndtr
from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from ingestion import constants, hrrr, mrms
from models.base_model import FlatData, PrecipitationForecastModel

# One lead time, the v0 focal lead
LEAD_TIMES_H = [model_config.FOCAL_LEAD_TIME]
# Radar-only MRMS in the hour ending at init_time. It is out within minutes, so it is available
# when the HRRR run is published (pass 2 takes about an hour longer).
RADAR_VAR = "precipitation_radar_only_surface"
RADAR_PREDICTOR = "radar_precipitation_at_init"
AMOUNT = "total_precipitation_surface"
# Square rings around each cell, in cells (3 km): within 15 km, 15-45 km and 45-114 km.
# 38 cells is the most every 5x5 block cell has inside the 40-cell HRRR cache
RINGS = [(0, 5), (5, 15), (15, 38)]
# Distance to the nearest HRRR rain at or above this amount, capped at 30 cells (90 km)
NEAR_RAIN_MM = 0.1
DIST_CAP = 30
# Neighbourhood predictors: each ring's max (log1p mm) and share of cells at or above 1 mm, and
# log1p of the distance in cells to the nearest rain
RING_MAX = [f"hrrr_ring{i}_max" for i in range(len(RINGS))]
RING_SHARE = [f"hrrr_ring{i}_share" for i in range(len(RINGS))]
NEAR_RAIN = "hrrr_near_rain_distance"
SAME_HOUR = RING_MAX + RING_SHARE + [NEAR_RAIN]
# The same seven from the hours before and after (the same run's leads 1 h shorter and longer),
# as the wetter of the two hours (the nearer rain for the distance)
NEARBY_HOURS = [f"{v}_nearby_hours" for v in SAME_HOUR]
NEIGHBOURHOOD = SAME_HOUR + NEARBY_HOURS
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500


def _ring_max(a: np.ndarray, r1: int, r2: int) -> np.ndarray:
    """Max of a (time, y, x) over the square ring r1 < distance <= r2 cells around each cell, as
    the max of four rectangles. Cells off the grid count as 0."""
    if r1 == 0:
        return maximum_filter(a, size=(1, 2 * r2 + 1, 2 * r2 + 1), mode="constant", cval=0)
    ny, nx = a.shape[1:]
    pad = np.pad(a, ((0, 0), (r2, r2), (r2, r2)))
    d = r2 - r1
    out = np.zeros_like(a)
    # (row offset, col offset, height, width) of the top, bottom, left and right rectangles
    for dy, dx, h, w in [(-r2, -r2, d, 2 * r2 + 1), (r1 + 1, -r2, d, 2 * r2 + 1),
                         (-r1, -r2, 2 * r1 + 1, d), (-r1, r1 + 1, 2 * r1 + 1, d)]:
        m = maximum_filter(pad, size=(1, h, w), mode="constant", cval=0)
        y0, x0 = r2 + dy + h // 2, r2 + dx + w // 2
        out = np.maximum(out, m[:, y0:y0 + ny, x0:x0 + nx])
    return out


def _ring_share(a: np.ndarray, r1: int, r2: int) -> np.ndarray:
    """Share of the ring's cells with HRRR >= 1 mm. Cells off the grid count as dry."""
    wet = (a >= 1).astype(np.float32)
    def box(r):
        n = 2 * r + 1
        return uniform_filter(wet, size=(1, n, n), mode="constant", cval=0) * n * n
    inner = box(r1) if r1 else 0
    return (box(r2) - inner) / ((2 * r2 + 1) ** 2 - ((2 * r1 + 1) ** 2 if r1 else 0))


def _near_rain(a: np.ndarray) -> np.ndarray:
    """Distance in cells to the nearest HRRR >= NEAR_RAIN_MM, capped at DIST_CAP."""
    out = np.full(a.shape, DIST_CAP, np.float32)
    for i, wet in enumerate(a >= NEAR_RAIN_MM):
        if wet.any():
            out[i] = np.minimum(distance_transform_edt(~wet), DIST_CAP)
    return out


def neighbourhood_predictors(amount: xr.DataArray) -> dict:
    """The neighbourhood predictors for HRRR amounts with dims (..., y, x)."""
    a = np.nan_to_num(amount.values.reshape(-1, *amount.shape[-2:])).astype(np.float32)
    wrap = lambda v: amount.copy(data=v.reshape(amount.shape))
    out = {}
    for name, (r1, r2) in zip(RING_MAX, RINGS):
        out[name] = wrap(np.log1p(_ring_max(a, r1, r2)))
    for name, (r1, r2) in zip(RING_SHARE, RINGS):
        out[name] = wrap(_ring_share(a, r1, r2))
    out[NEAR_RAIN] = wrap(np.log1p(_near_rain(a)))
    return out


def nearby_hours_predictors(amount: xr.DataArray, lead_h: int) -> dict:
    """The SAME_HOUR predictors from each run's leads lead_h - 1 and lead_h + 1, combined, labelled
    with lead_h. amount has dims (init_time, lead_time, y, x) and holds every lead."""
    def at(h):
        a = amount.sel(lead_time=amount.lead_time.values == np.timedelta64(h, "h"))
        a = a.drop_vars([c for c in a.coords if c not in a.dims])
        a = a.assign_coords(lead_time=np.array([lead_h], dtype="timedelta64[h]").astype(a.lead_time.dtype))
        return neighbourhood_predictors(a)
    before, after = at(lead_h - 1), at(lead_h + 1)
    return {
        f"{v}_nearby_hours": np.fmin(before[v], after[v]) if v == NEAR_RAIN else np.fmax(before[v], after[v])
        for v in SAME_HOUR
    }


class ModelV28(PrecipitationForecastModel):
    """v2.6 with its predictive draws linked across cells by a Gaussian copula, so each hour's
    draws have realistic storm sizes and block totals. Each hour gets a standard normal field
    over the block with correlation exp(-(d / L)^a) between cells d km apart; each cell's hurdle
    and amount come from one uniform, as in v1.8. The Stan fit is v2.6's (each cell's
    distribution is unchanged); L and a are chosen after it so the training draws' correlation
    by distance matches the observations' (fit_dependence).
    """

    threaded = True
    metric_from_quick_fit = True
    block_cells = model_config.BLOCK_CELLS
    copula_range_km = None  # L, set by fit_dependence; None draws each cell independently
    copula_power = 1.0  # a (0 < a <= 2 keeps the correlation valid)
    dependence = None  # correlation by distance: observed, independent and copula draws

    def priors(self) -> dict:
        # v2.3's priors plus the neighbourhood coefficients'
        J = len(NEIGHBOURHOOD)
        return {
            "prior_alpha_mu_hurdle": -3,  # Blend dry, average moisture: rain is rare (~5%)
            "prior_alpha_sigma_hurdle": 1,  # 1 sd spans ~2-12%
            # 1 sd range 0-6: a 1 mm blend lifts the chance of rain from ~5% to as much as ~76%
            "prior_coef_mu_hurdle": 3,
            "prior_coef_sigma_hurdle": 3,
            # Moisture coef 1 sd range 0-2: +1 sd lifts the chance of rain to as much as ~27%
            "prior_beta_mu_hurdle": [1.0],
            "prior_beta_sigma_hurdle": [1.0],
            "prior_alpha_mu_amount": -1.0,  # Blend dry, average moisture: mean ~0.4 mm (e^-1)
            "prior_alpha_sigma_amount": 1.0,  # 1 sd: mean ~0.14-1 mm
            # 1 sd range 0-1: from no effect to mean proportional to 1 + blend mm
            "prior_coef_mu_amount": 0.5,
            "prior_coef_sigma_amount": 0.5,
            "prior_beta_mu_amount": [0.25],  # Moisture: 1 sd range 1-1.6x per sd
            "prior_beta_sigma_amount": [0.25],
            "prior_spread_mu": 0.0,  # c is the sd at a 1 mm mean: median 1 mm, 1 sd ~0.37-2.7 mm
            "prior_spread_sigma": 1.0,
            # Centred on v1.5's p = 0.5; 1 sd range 0-1 reaches a constant coefficient of variation
            "prior_power_mu": 0.5,
            "prior_power_sigma": 0.5,
            # Half-normal sd 0.5: most blocks have cells within ~1.6x of each other in the odds
            # of rain and in the mean amount
            "prior_tau_sigma_hurdle": 0.5,
            "prior_tau_sigma_amount": 0.5,
            "prior_rho_a": 2.0,  # LKJ(2) on the 2 x 2 correlation, mildly towards 0
            "prior_rho_b": 2.0,
            # Neighbourhood predictors, per sd of each (they're standardized). They overlap, so
            # centred on 0: 1 sd scales the odds of rain by 0.37-2.7x
            "prior_nbhd_mu_hurdle": [0.0] * J,
            "prior_nbhd_sigma_hurdle": [1.0] * J,
            "prior_nbhd_mu_amount": [0.0] * J,  # 1 sd scales the mean amount by 0.6-1.6x
            "prior_nbhd_sigma_amount": [0.5] * J,
            "prior_weight_a": 1.0,  # Radar weights uniform on 0-1
            "prior_weight_b": 1.0,
        }

    def load_data(self, windows=None, assume_downloaded: bool = True):
        X, y = super().load_data(windows, assume_downloaded)
        windows = model_config.TRAIN_WINDOWS if windows is None else windows
        cache_dir = constants.cache_dir(model_config.TARGET_WATERSHED)
        grid = hrrr.load_grid(cache_dir, model_config.BUFFER_CELLS)
        radar = xr.concat(
            [
                mrms.rate_to_hourly_mm(
                    mrms.regrid_to_grid(mrms.load(cache_dir, s, e, [RADAR_VAR]), grid)[RADAR_VAR]
                )
                for s, e in windows
            ],
            dim="time",
        )
        at_init = radar.reindex(time=X.init_time.values)
        # A few hours (~0.3%) have no radar-only file; use pass 2 for that hour instead. If both
        # are missing (6 runs in training, 1 in validation), assume no rain, so every version in
        # the group is scored on the same forecasts.
        pass2 = y["precipitation_surface"].reindex(time=X.init_time.values)
        at_init = at_init.fillna(pass2).fillna(0).rename(time="init_time").drop_vars(
            ["latitude", "longitude"], errors="ignore"
        )
        radar_x = at_init.broadcast_like(X["precipitable_water_atmosphere"])
        X = X.assign({RADAR_PREDICTOR: radar_x.transpose(*X["precipitable_water_atmosphere"].dims)})
        return ForecastVariables.validate(X), y

    def transform_parameters(self, X, X_reference):
        # Amounts stay in mm; the Stan model blends them before the log1p. The neighbourhood
        # predictors are standardized with the training forecasts' mean and sd.
        X_t = super().transform_parameters(X, X_reference)
        X_t = X_t.assign(total_precipitation_surface=X["total_precipitation_surface"])
        return X_t.assign({
            v: (X[v] - float(X_reference[v].mean())) / float(X_reference[v].std())
            for v in NEIGHBOURHOOD
        })

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        leads = np.array(LEAD_TIMES_H, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        amount = X[AMOUNT].transpose("init_time", "lead_time", "y", "x")
        nearby = [nearby_hours_predictors(amount, h) for h in LEAD_TIMES_H]
        X = X.sel(lead_time=leads)
        # Over the full grid first, so cells at the block's edge see beyond it
        X = X.assign(neighbourhood_predictors(X[AMOUNT].transpose(..., "y", "x")))
        X = X.assign({v: xr.concat([n[v] for n in nearby], dim="lead_time") for v in NEARBY_HOURS})
        return self.filter_block(X, self.block_cells)

    def restrict_quick(self) -> None:
        self.block_cells = model_config.QUICK_BLOCK_CELLS

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        cols = {name: i for i, name in enumerate(flat.predictors)}
        X = np.asarray(flat.stan_data["X"])
        other = [i for name, i in cols.items()
                 if name not in (AMOUNT, RADAR_PREDICTOR, *NEIGHBOURHOOD)]
        return dict(
            **{**flat.stan_data, "X": X[:, other], "K": len(other)},
            hrrr=X[:, cols[AMOUNT]],
            radar=X[:, cols[RADAR_PREDICTOR]],
            Z=X[:, [cols[v] for v in NEIGHBOURHOOD]],
            J=len(NEIGHBOURHOOD),
            rain_threshold=model_config.RAIN_THRESHOLD_MM,
            grainsize=GRAINSIZE,
            **self.priors(),
            use_likelihood=int(use_likelihood),
            # Cell centres in km, for the copula (unused by Stan)
            cell_y_km=np.asarray(flat.cells.get_level_values(0), dtype=float) / 1000,
            cell_x_km=np.asarray(flat.cells.get_level_values(1), dtype=float) / 1000,
        )

    def initial_values(self, data: dict, chains: int) -> list:
        # Stan's random starts (uniform -2 to 2) can put the mean amount orders of magnitude off;
        # chains then spend warmup stuck there and adapt a step size that doesn't fit the posterior
        rng = np.random.default_rng(model_config.SEED)
        L, J, K, C = data["N_lead"], data["J"], data["K"], data["N_cell"]
        lead = np.asarray(data["lead_idx"]) - 1
        y, blend = np.asarray(data["Y"]), np.log1p(np.asarray(data["hrrr"]))
        wet = y >= data["rain_threshold"]
        coef_h, coef_a = 2.0, 0.5
        alpha_h, alpha_a = np.zeros(L), np.zeros(L)
        for l in range(L):
            rate = np.clip(wet[lead == l].mean(), 1e-3, 0.5)
            alpha_h[l] = np.log(rate / (1 - rate)) - coef_h * blend[lead == l].mean()
            w = wet & (lead == l)
            alpha_a[l] = np.log(y[w].mean()) - coef_a * blend[w].mean()

        def jitter(x, size=None):
            return (np.asarray(x) + rng.uniform(-0.2, 0.2, size if size else np.shape(x))).tolist()

        return [
            dict(
                alpha_hurdle=jitter(alpha_h), coef_hurdle=jitter([coef_h] * L),
                weight_hurdle=list(rng.uniform(0.3, 0.7, L)), theta_hurdle=jitter(np.zeros((L, J))),
                beta_hurdle=jitter(np.zeros((L, K))),
                alpha_amount=jitter(alpha_a), coef_amount=jitter([coef_a] * L),
                weight_amount=list(rng.uniform(0.3, 0.7, L)), theta_amount=jitter(np.zeros((L, J))),
                beta_amount=jitter(np.zeros((L, K))),
                spread=list(np.exp(rng.uniform(-0.3, 0.3, L))), power=jitter([0.5] * L),
                z_hurdle=jitter(np.zeros(C)), z_amount=jitter(np.zeros(C)),
                tau_hurdle=float(rng.uniform(0.05, 0.2)), tau_amount=float(rng.uniform(0.05, 0.2)),
                rho_cell=float(rng.uniform(-0.2, 0.2)),
            )
            for _ in range(chains)
        ]

    def _params(self, fit) -> dict:
        # The neighbourhood coefficients per sd are transformed parameters (nbhd = R^-1 theta)
        nbhd = {f"nbhd_{part}": fit.stan_variable(f"nbhd_{part}") for part in ("hurdle", "amount")}
        return {**super()._params(fit), **nbhd}

    def _marginals(self, params: dict, data: dict, d: slice):
        """Chance of rain and the gamma's shape and scale for each draw in d and each row."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        Z = np.asarray(data["Z"])
        z_h, z_a = params["z_hurdle"][d], params["z_amount"][d]
        rho = params["rho_cell"][d][:, None]
        cell = {
            "hurdle": params["tau_hurdle"][d][:, None] * z_h,
            "amount": params["tau_amount"][d][:, None] * (rho * z_h + np.sqrt(1 - rho**2) * z_a),
        }

        def linear(part):
            w = params[f"weight_{part}"][d][:, li]
            return (
                params[f"alpha_{part}"][d][:, li]
                + cell[part][:, ci]
                + params[f"coef_{part}"][d][:, li] * np.log1p(w * radar + (1 - w) * hrrr_mm)
                + np.einsum("nj,dnj->dn", Z, params[f"nbhd_{part}"][d][:, li, :])
                + np.einsum("nk,dnk->dn", X, params[f"beta_{part}"][d][:, li, :])
            )

        p_rain = 1 / (1 + np.exp(-linear("hurdle")))
        log_m = linear("amount")
        shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
        return p_rain, shape, np.exp(log_m) / shape

    @staticmethod
    def _cell_distances(data: dict) -> np.ndarray:
        y, x = np.asarray(data["cell_y_km"]), np.asarray(data["cell_x_km"])
        return np.hypot(y[:, None] - y[None, :], x[:, None] - x[None, :])

    def _latent(self, n_draws: int, data: dict, rng, range_km, power) -> np.ndarray:
        """Standard normal values (draws, rows), correlated across the cells of each hour."""
        if not range_km:
            return rng.standard_normal((n_draws, len(data["Y"])))
        chol = np.linalg.cholesky(np.exp(-(self._cell_distances(data) / range_km) ** power))
        z = rng.standard_normal((n_draws, data["N_init"], data["N_cell"])) @ chol.T
        return z[:, np.asarray(data["init_idx"]) - 1, np.asarray(data["cell_idx"]) - 1]

    def _draws(self, params, data, rng, range_km, power=1.0, n_draws=None) -> np.ndarray:
        n_draws = params["alpha_hurdle"].shape[0] if n_draws is None else n_draws
        out = np.empty((n_draws, len(data["Y"])), dtype=np.float32)
        for start in range(0, n_draws, 250):
            d = slice(start, min(start + 250, n_draws))
            p_rain, shape, scale = self._marginals(params, data, d)
            uu = ndtr(self._latent(d.stop - d.start, data, rng, range_km, power))
            # Hurdle and amount from one uniform: dry below 1 - p, then the amount's quantile
            wet = uu > 1 - p_rain
            v = (uu[wet] - (1 - p_rain[wet])) / p_rain[wet]
            block = np.zeros(uu.shape, dtype=np.float32)
            block[wet] = gammaincinv(shape[wet], np.clip(v, 1e-12, 1 - 1e-12)) * scale[wet]
            out[d] = block
        return out

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        return self._draws(params, data, rng, self.copula_range_km, self.copula_power)

    def _corr_by_distance(self, values: np.ndarray, data: dict) -> dict:
        """Correlation of log1p amounts between cells, by distance (km), over hours with rain
        somewhere in the block, averaged over draws (as in the v2 report)."""
        values = np.atleast_2d(values)
        dist = np.round(self._cell_distances(data), 2)
        iu = np.triu_indices(data["N_cell"], 1)
        hours = np.full((values.shape[0], data["N_init"], data["N_cell"]), np.nan, dtype=np.float32)
        hours[:, np.asarray(data["init_idx"]) - 1, np.asarray(data["cell_idx"]) - 1] = values
        out = {}
        per_draw = []
        for h in hours:
            h = h[~np.isnan(h).any(1)]
            h = h[(h >= model_config.RAIN_THRESHOLD_MM).any(1)]
            with np.errstate(invalid="ignore", divide="ignore"):
                per_draw.append(np.corrcoef(np.log1p(h).T)[iu])
        c = np.nanmean(per_draw, axis=0)
        for dd in np.unique(dist[iu]):
            out[float(dd)] = float(np.nanmean(c[dist[iu] == dd]))
        return out

    def fit_dependence(self, params: dict, data: dict, rng: np.random.Generator) -> None:
        """Pick L and a so the training draws' correlation by distance matches the observations'.
        For each a, bisect L to match the nearest distance (the draws' correlation rises with L),
        then keep the a with the smallest squared error over all distances. Same random numbers
        at every step."""
        observed = self._corr_by_distance(np.asarray(data["Y"]), data)
        dists = sorted(observed)
        seed = int(rng.integers(2**31))

        def corr(range_km, power=1.0, n_draws=50):
            draws = self._draws(params, data, np.random.default_rng(seed), range_km, power, n_draws=n_draws)
            return self._corr_by_distance(draws, data)

        best = None
        # Smaller a can't reach the observed 3 km correlation at any L on this block, and a near 2
        # makes the correlation matrix numerically singular (checked on v2.6's fit)
        for power in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5):
            lo, hi = 0.0, 300.0
            for _ in range(12):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if corr(mid, power)[dists[0]] < observed[dists[0]] else (lo, mid)
            range_km = (lo + hi) / 2
            c = corr(range_km, power)
            err = sum((c[dd] - observed[dd]) ** 2 for dd in dists)
            print(f"  a = {power}: L = {range_km:.1f} km, squared error {err:.4f}")
            if best is None or err < best[0]:
                best = (err, range_km, power, c)
        _, range_km, self.copula_power, linked = best
        self.copula_range_km = round(range_km, 1)
        indep = corr(None)
        self.dependence = [
            {"distance (km)": round(dd, 1), "observed": round(observed[dd], 3),
             "independent draws": round(indep[dd], 3), "copula draws": round(linked[dd], 3)}
            for dd in dists
        ]
        print(f"Copula: correlation exp(-(d / {self.copula_range_km} km)^{self.copula_power})")
        for row in self.dependence:
            print("  " + ", ".join(f"{k} {v}" for k, v in row.items()))
