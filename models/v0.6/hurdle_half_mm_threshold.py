from pandera.typing.xarray import Dataset

from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel


# Hurdle threshold for this model only. Scoring still uses the 0.1 mm wet-hour threshold.
RAIN_THRESHOLD_MM = 0.5


class ModelV06(PrecipitationForecastModel):
    """v0.5 with the hurdle raised from 0.1 mm to 0.5 mm. Dropping the smallest amounts narrows
    the lognormal spread. The lognormal isn't truncated at the threshold, so a few rainy draws
    fall below 0.5 mm; truncating it widened the spread and scored worse.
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
            # 1 sd range: forecast coef 0.75-1.25 (a 1 mm forecast multiplies the median by 1.7-2.4), moisture coef 0.15-0.35 (1.2-1.4x per sd)
            "prior_beta_sigma_amount": [0.25, 0.1],
            "prior_sigma": 1.5,  # Exponential rate: median sigma ~0.5 (68% of hours within ~1.6x of the median), 5% chance sigma > 2 (7x)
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
