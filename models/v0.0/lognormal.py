import numpy as np
from pandera.typing.xarray import Dataset

from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel

# Lognormal needs positive amounts, so observed hours below this are set to it.
MIN_PRECIP_MM = 0.01


class ModelV0(PrecipitationForecastModel):
    def priors(self) -> dict:
        # Log-mm scale: mu = alpha + beta1 * log1p(total_precipitation_surface) + beta2 * precipitable_water_atmosphere (standardized).
        # Priors are weakly informative. With this much data, the data drives the posterior, not the priors.
        return {
            # When HRRR predicts no rain and moisture is average, the median should be close to the 0.01 mm floor,
            # so set the intercept near that value (e^-4 ~ 0.02 mm)
            "prior_alpha_mu": -4.0,
            "prior_alpha_sigma": 1.0,  # 1 sd of alpha has median precipitation values between ~0.007-0.05 mm
            # More forecast rain should mean more observed rain. Available moisture is also likely positively correlated,
            # but to a smaller effect and with less certainty.
            "prior_beta_mu": [1.0, 0.25],
            # Both predictors are expected to have a positive effect, but allow for a wide range of uncertainty
            "prior_beta_sigma": [0.5, 0.5],
            "prior_sigma": 1.0,  # Exponential rate so median sigma ~0.7 and 68% of hours land within ~2x of the median.
        }

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        return self.filter_focal_lead_time(self.filter_focal_cell(X))

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        stan_data = dict(
            flat.stan_data, Y=np.maximum(flat.stan_data["Y"], MIN_PRECIP_MM)
        )
        return dict(**stan_data, **self.priors(), use_likelihood=int(use_likelihood))
