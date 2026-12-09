from pandera.typing.xarray import Dataset

from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel


# Hurdle threshold for this model only. Scoring still uses the 0.1 mm wet-hour threshold.
RAIN_THRESHOLD_MM = 0.5


class ModelV07(PrecipitationForecastModel):
    """v0.6 with wider priors on the amount intercept and coefficients. Gamma and Weibull amounts,
    with and without truncation, were also tested and scored no better than the lognormal.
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
            # Rain amount in rainy hours (log-mm scale). Wider than v0.6, whose forecast coef prior sat ~3 sd from its posterior
            "prior_alpha_mu_amount": 0.0,  # HRRR dry, average moisture: median ~1 mm (e^0)
            "prior_alpha_sigma_amount": 1.0,  # 1 sd of alpha has median between ~0.37-2.7 mm
            # 1 sd range: forecast coef 0-1 (a 1 mm forecast multiplies the median by 1-2x), moisture coef 0-0.5 (1-1.65x per sd)
            "prior_beta_mu_amount": [0.5, 0.25],
            "prior_beta_sigma_amount": [0.5, 0.25],
            "prior_sigma": 1.5,  # Exponential rate, as in v0.6. A wider sigma prior blew up the prior predictive
        }

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        return self.filter_focal_lead_time(self.filter_focal_cell(X))

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        return dict(
            **flat.stan_data,
            rain_threshold=RAIN_THRESHOLD_MM,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )
