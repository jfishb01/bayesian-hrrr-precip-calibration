import numpy as np
import xarray as xr
from scipy.ndimage import distance_transform_edt, maximum_filter, uniform_filter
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
# Wet hours at or above this (mm) follow a generalized Pareto tail instead of the gamma
TAIL_MM = 5.0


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


class ModelV27(PrecipitationForecastModel):
    """v2.6 with a generalized Pareto tail on the amount above TAIL_MM. The tail keeps the gamma's
    chance of passing TAIL_MM. Its scale varies with the blended amount, since excesses were too
    small when HRRR was dry and too large when it was wet, and one shape xi sets its reach.
    """

    threaded = True
    metric_from_quick_fit = True
    block_cells = model_config.BLOCK_CELLS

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
            # GPD scale of the excess over TAIL_MM, log(sigma) = tail_a + tail_b * blend. Median
            # 3 mm at a dry blend (1 sd 1.4-6.4 mm); tail_b shrinks or grows it per log1p mm
            "prior_tail_a_mu": 1.1,
            "prior_tail_a_sigma": 0.75,
            "prior_tail_b_mu": 0.0,
            "prior_tail_b_sigma": 0.5,
            # GPD shape, firm near 0.1 (bounded to 0-0.5): a reach well past the gamma's but not
            # the runaway tails of v2.1
            "prior_xi_mu": 0.1,
            "prior_xi_sigma": 0.1,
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
            tail_threshold=TAIL_MM,
            grainsize=GRAINSIZE,
            **self.priors(),
            use_likelihood=int(use_likelihood),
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
                tail_a=jitter([1.1] * L), tail_b=jitter([0.0] * L),
                xi=list(rng.uniform(0.05, 0.15, L)),
            )
            for _ in range(chains)
        ]

    def _params(self, fit) -> dict:
        # The neighbourhood coefficients per sd are transformed parameters (nbhd = R^-1 theta)
        nbhd = {f"nbhd_{part}": fit.stan_variable(f"nbhd_{part}") for part in ("hurdle", "amount")}
        return {**super()._params(fit), **nbhd}

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        Z = np.asarray(data["Z"])
        n_draws = params["alpha_hurdle"].shape[0]
        out = np.empty((n_draws, len(li)), dtype=np.float32)
        for start in range(0, n_draws, 250):
            d = slice(start, start + 250)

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

            eta = linear("hurdle")
            rain = rng.random(eta.shape) < 1 / (1 + np.exp(-eta))
            log_m = linear("amount")
            m = np.exp(log_m)
            shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
            amount = rng.gamma(shape, m / shape)
            # Above TAIL_MM, replace the gamma's draw with the GPD tail (same chance of passing it)
            dd, nn = np.nonzero(rain & (amount >= TAIL_MM))
            w = params["weight_amount"][d][:, li][dd, nn]
            blend = np.log1p(w * radar[nn] + (1 - w) * hrrr_mm[nn])
            sigma = np.exp(params["tail_a"][d][:, li][dd, nn] + params["tail_b"][d][:, li][dd, nn] * blend)
            xi = params["xi"][d][:, li][dd, nn]
            u = rng.random(len(dd))
            amount[dd, nn] = TAIL_MM + sigma / xi * ((1 - u) ** -xi - 1)
            out[d] = np.where(rain, amount, 0.0)
        return out
