import numpy as np
import xarray as xr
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
NEIGHBOURHOOD = "hrrr_neighbourhood_max"
# Neighbourhood half-width in cells: the max is over a (2r + 1) x (2r + 1) square, 15 km each way
NEIGHBOURHOOD_CELLS = 5
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500


class ModelV24(PrecipitationForecastModel):
    """v2.3 with the largest HRRR amount within NEIGHBOURHOOD_CELLS of each cell in the same hour
    as a predictor in both parts, for storms HRRR puts slightly in the wrong place.
    """

    threaded = True
    block_cells = model_config.BLOCK_CELLS

    def priors(self) -> dict:
        # v2.3's priors plus the neighbourhood coefficients'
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
            # Neighbourhood max, log1p mm. Most of its effect should come where the cell's own
            # HRRR is dry; 1 sd range -0.5-2.5 per log1p mm in the odds of rain
            "prior_nbhd_mu_hurdle": 1.0,
            "prior_nbhd_sigma_hurdle": 1.5,
            "prior_nbhd_mu_amount": 0.0,  # 1 sd: a 1 mm max scales the mean by 0.7-1.4x
            "prior_nbhd_sigma_amount": 0.5,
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
        X = X.sel(lead_time=leads)
        # Max over the full grid first, so cells at the block's edge see beyond it
        width = 2 * NEIGHBOURHOOD_CELLS + 1
        nbhd = X[AMOUNT].rolling(y=width, x=width, center=True, min_periods=1).max()
        return self.filter_block(X.assign({NEIGHBOURHOOD: nbhd}), self.block_cells)

    def restrict_quick(self) -> None:
        self.block_cells = model_config.QUICK_BLOCK_CELLS

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        cols = {name: i for i, name in enumerate(flat.predictors)}
        X = np.asarray(flat.stan_data["X"])
        other = [i for name, i in cols.items() if name not in (AMOUNT, RADAR_PREDICTOR, NEIGHBOURHOOD)]
        return dict(
            **{**flat.stan_data, "X": X[:, other], "K": len(other)},
            hrrr=X[:, cols[AMOUNT]],
            radar=X[:, cols[RADAR_PREDICTOR]],
            nbhd=X[:, cols[NEIGHBOURHOOD]],
            rain_threshold=model_config.RAIN_THRESHOLD_MM,
            grainsize=GRAINSIZE,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        hrrr_mm, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        log_nbhd = np.log1p(np.asarray(data["nbhd"]))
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
                    + params[f"nbhd_{part}"][d][:, li] * log_nbhd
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
