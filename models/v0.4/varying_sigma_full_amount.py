from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel


class ModelV04(PrecipitationForecastModel):
    """v0.3 fit the lognormal to the amount above the rain threshold. That turned light rain hours into
    tiny values (0.1 mm -> 0.001 mm), which inflated the spread. Here the lognormal fits the full
    amount in wet hours. Otherwise the same as v0.3.
    """

    def priors(self) -> dict:
        # Predictors: log1p(total_precipitation_surface) and precipitable_water_atmosphere (standardized).
        # Priors are weakly informative. With this much data, the data drives the posterior, not the priors.
        return {
            "prior_alpha_mu_hurdle": -3,  # Chance of rain (logit scale). If HRRR doesn't predict rain, rain is rare (~5%)
            "prior_alpha_sigma_hurdle": 1,  # 1 sd of alpha spans ~2-12% chance of rain when HRRR predicts no rain
            # Forecast coef 1 sd range is 0-6: a 1 mm forecast lifts the chance of rain from ~5% to as much as ~76%
            # Moisture coef 1 sd range is 0-2: +1 sd of moisture lifts it from ~5% to as much as ~27%
            # Each has a ~16% chance of being negative
            "prior_beta_mu_hurdle": [3, 1.0],
            "prior_beta_sigma_hurdle": [3, 1],
            # Rain amount in rainy hours (log-mm scale)
            "prior_alpha_mu_amount": -1.0,  # HRRR dry, average moisture: median ~0.4 mm (e^-1)
            "prior_alpha_sigma_amount": 1.0,  # 1 sd of alpha has median between ~0.14-1 mm
            "prior_beta_mu_amount": [
                1.0,
                0.25,
            ],  # Median rain roughly proportional to 1 + forecast mm
            "prior_beta_sigma_amount": [0.25, 0.1],
            # Spread of the amount (log sigma), linear in log1p(forecast precipitation)
            "prior_alpha_mu_spread": 0.0,  # HRRR dry: median sigma ~1
            "prior_alpha_sigma_spread": 0.5,  # 1 sd of alpha has sigma between ~0.6-1.6
            "prior_beta_mu_spread": 0.0,  # No assumed direction: the data decide if the spread grows or shrinks
            # Wide so the data dominate. 1 sd scales sigma by ~0.55-1.8x at a 10 mm forecast
            "prior_beta_sigma_spread": 0.25,
        }

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        return self.filter_focal_lead_time(self.filter_focal_cell(X))

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        return dict(
            **flat.stan_data,
            rain_threshold=model_config.RAIN_THRESHOLD_MM,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )
