import numpy as np
import xarray as xr
from scipy.special import gammaincinv, ndtr
from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from ingestion import constants, hrrr, mrms
from models.base_model import FlatData, PrecipitationForecastModel

# Every HRRR lead time with a precipitation forecast (lead 0 has none)
LEAD_TIMES_H = list(range(1, 19))
# Radar-only MRMS in the hour ending at init_time. It is out within minutes, so it is available
# when the HRRR run is published (pass 2 takes about an hour longer).
RADAR_VAR = "precipitation_radar_only_surface"
RADAR_PREDICTOR = "radar_precipitation_at_init"
AMOUNT = "total_precipitation_surface"
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500


class ModelV18(PrecipitationForecastModel):
    """v1.7 with predictive draws linked across lead times. The fit and each lead's forecast
    distribution are unchanged; only the draws differ. In v1.7 every hour of a draw was made
    independently, so a draw jumped between dry and wet from one hour to the next and multi-hour
    totals were too narrow. Here each forecast run and draw gets a latent AR(1) series over lead
    hours (a Gaussian copula), and each hour's amount is that hour's forecast quantile at the
    series' value. The correlation between consecutive hours, rho, is chosen after the fit so
    the training draws' lag-1 correlation matches the observations'.
    """

    threaded = True

    def __init__(self):
        self.rho = 0.0  # independent draws until fit_dependence sets it (e.g. prior predictive)
        self.dependence = None  # lag correlations of the training draws and observations

    def priors(self) -> dict:
        # v1.5's priors plus one on p, applied independently at every lead.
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
        # Amounts stay in mm; the Stan model blends them before the log1p.
        X_t = super().transform_parameters(X, X_reference)
        return X_t.assign(total_precipitation_surface=X["total_precipitation_surface"])

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        leads = np.array(LEAD_TIMES_H, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        return self.filter_focal_cell(X).sel(lead_time=leads)

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        cols = {name: i for i, name in enumerate(flat.predictors)}
        X = np.asarray(flat.stan_data["X"])
        other = [i for name, i in cols.items() if name not in (AMOUNT, RADAR_PREDICTOR)]
        return dict(
            **{**flat.stan_data, "X": X[:, other], "K": len(other)},
            hrrr=X[:, cols[AMOUNT]],
            radar=X[:, cols[RADAR_PREDICTOR]],
            rain_threshold=model_config.RAIN_THRESHOLD_MM,
            grainsize=GRAINSIZE,
            # Not used by Stan: the copula needs each row's lead hour and forecast run
            lead_hours=(flat.lead_times / np.timedelta64(1, "h")).astype(int),
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )

    def _marginals(self, params: dict, data: dict, d: slice):
        """Chance of rain and gamma shape and scale of the amount, (draws, rows), for draws d."""
        li = np.asarray(data["lead_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))

        def linear(part):
            w = params[f"weight_{part}"][d][:, li]
            return (
                params[f"alpha_{part}"][d][:, li]
                + params[f"coef_{part}"][d][:, li] * np.log1p(w * radar + (1 - w) * hrrr_mm)
                + np.einsum("nk,dnk->dn", X, params[f"beta_{part}"][d][:, li, :])
            )

        p_rain = 1 / (1 + np.exp(-linear("hurdle")))
        log_m = linear("amount")
        shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
        return p_rain, shape, np.exp(log_m) / shape

    @staticmethod
    def _paths(data: dict):
        """Rows ordered by forecast run (and cell), then lead hour: the order, each row's previous
        row in its run (-1 if first), the hours since it and its position in the run."""
        hours = np.asarray(data["lead_hours"])[np.asarray(data["lead_idx"]) - 1]
        run = np.asarray(data["init_idx"]) * (int(np.max(data["cell_idx"])) + 1) + np.asarray(data["cell_idx"])
        order = np.lexsort((hours, run))
        prev = np.full(len(order), -1)
        same = run[order][1:] == run[order][:-1]
        prev[order[1:][same]] = order[:-1][same]
        gap = np.where(prev >= 0, hours - hours[np.maximum(prev, 0)], 0)
        idx = np.arange(len(order))
        first = np.maximum.accumulate(np.where(np.r_[True, ~same], idx, 0))
        pos = np.empty(len(order), dtype=int)
        pos[order] = idx - first
        return order, prev, gap, pos

    def _latent(self, n_draws: int, data: dict, rng, rho: float) -> np.ndarray:
        """Standard normal AR(1) series over each run's lead hours, (draws, rows)."""
        order, prev, gap, pos = self._paths(data)
        z = rng.standard_normal((n_draws, len(order)))
        r = rho ** gap
        # Step through positions in the run, vectorised over runs, so prev is always done first
        for step in range(1, pos.max() + 1):
            rows = np.flatnonzero(pos == step)
            z[:, rows] = r[rows] * z[:, prev[rows]] + np.sqrt(1 - r[rows] ** 2) * z[:, rows]
        return z

    def _draws(self, params, data, rng, rho, n_draws=None) -> np.ndarray:
        n_total = params["alpha_hurdle"].shape[0]
        n_draws = n_total if n_draws is None else n_draws
        out = np.zeros((n_draws, len(data["Y"])), dtype=np.float32)
        for start in range(0, n_draws, 250):
            d = slice(start, min(start + 250, n_draws))
            p_rain, shape, scale = self._marginals(params, data, d)
            uu = ndtr(self._latent(d.stop - d.start, data, rng, rho))
            # Hurdle and amount from one uniform: dry below 1 - p, then the amount's quantile
            wet = uu > 1 - p_rain
            v = (uu[wet] - (1 - p_rain[wet])) / p_rain[wet]
            block = np.zeros(uu.shape, dtype=np.float32)
            block[wet] = gammaincinv(shape[wet], np.clip(v, 1e-12, 1 - 1e-12)) * scale[wet]
            out[d] = block
        return out

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        return self._draws(params, data, rng, self.rho)

    @staticmethod
    def _lag_corr(values: np.ndarray, data: dict, lag: int) -> float:
        """Correlation of log1p amounts `lag` hours apart within the same run, pooled over draws."""
        order, prev, gap, _ = ModelV18._paths(data)
        # Walk back `lag` steps along each run (leads are consecutive hours)
        back = np.arange(len(order))
        for _ in range(lag):
            back = np.where(back >= 0, prev[np.maximum(back, 0)], -1)
        ok = back >= 0
        a = np.log1p(values[..., ok]).ravel()
        b = np.log1p(values[..., back[ok]]).ravel()
        return float(np.corrcoef(a, b)[0, 1])

    def fit_dependence(self, params: dict, data: dict, rng: np.random.Generator) -> None:
        """Pick rho so the training draws' lag-1 correlation matches the observations'. The
        draws' correlation rises with rho, so bisect, with the same random numbers each step."""
        target = self._lag_corr(np.asarray(data["Y"]), data, 1)
        seed = int(rng.integers(2**31))

        def lag1(rho):
            draws = self._draws(params, data, np.random.default_rng(seed), rho, n_draws=200)
            return self._lag_corr(draws, data, 1)

        lo, hi = 0.0, 0.99
        for _ in range(12):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if lag1(mid) < target else (lo, mid)
        self.rho = round((lo + hi) / 2, 3)
        draws = self._draws(params, data, np.random.default_rng(seed), self.rho, n_draws=200)
        indep = self._draws(params, data, np.random.default_rng(seed), 0.0, n_draws=200)
        self.dependence = [
            {
                "lag (h)": lag,
                "observed": round(self._lag_corr(np.asarray(data["Y"]), data, lag), 3),
                "independent draws": round(self._lag_corr(indep, data, lag), 3),
                "copula draws": round(self._lag_corr(draws, data, lag), 3),
            }
            for lag in (1, 2, 3, 6)
        ]

    def report_sections(self) -> list[str]:
        if self.dependence is None:
            return []
        cols = list(self.dependence[0])
        return [
            "## Copula across lead times",
            f"Correlation between consecutive hours of the latent series: rho = {self.rho}, chosen "
            "so the training draws' lag-1 correlation of log1p amounts matches the observations'. "
            "The other lags are a check on the AR(1) form (training window, 200 draws).",
            "\n".join(
                ["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
                + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in self.dependence]
            ),
        ]
