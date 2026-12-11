import numpy as np
import xarray as xr
from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from ingestion import constants, hrrr, mrms
from models.base_model import FlatData, PrecipitationForecastModel

# Lead times fitted (hours): dense early, where observed rain at init should matter most
LEAD_TIMES_H = [1, 2, 3, 6, 12, 18]
# Radar-only MRMS in the hour ending at init_time. It is out within minutes, so it is available
# when the HRRR run is published (pass 2 takes about an hour longer).
RADAR_VAR = "precipitation_radar_only_surface"
RADAR_PREDICTOR = "radar_precipitation_at_init"
AMOUNT = "total_precipitation_surface"
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500


class ModelV16(PrecipitationForecastModel):
    """v1.5 with the sd of the gamma amount set to c * m^p, with p fitted at each lead instead of
    fixed at 0.5. In v1.5 the gamma's tail was too light (heavy-rain hours under-predicted even
    in-sample), and in v1.4 the lognormal's too heavy. p = 1 gives a constant coefficient of
    variation like the lognormal, but with the gamma's lighter tail.
    """

    threaded = True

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
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        n_draws = params["alpha_hurdle"].shape[0]
        out = np.empty((n_draws, len(li)), dtype=np.float32)
        for start in range(0, n_draws, 250):
            d = slice(start, start + 250)

            def linear(part):
                w = params[f"weight_{part}"][d][:, li]
                return (
                    params[f"alpha_{part}"][d][:, li]
                    + params[f"coef_{part}"][d][:, li] * np.log1p(w * radar + (1 - w) * hrrr_mm)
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
