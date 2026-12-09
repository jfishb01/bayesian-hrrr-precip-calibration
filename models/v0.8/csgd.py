from pandera.typing.xarray import Dataset

from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel

# Amounts below this are treated as no rain (MRMS noise floor; matches the 0.1 mm wet-hour threshold)
CENSOR_MM = 0.1


class ModelV08(PrecipitationForecastModel):
    """Censored shifted gamma (Scheuerer & Hamill 2015) in place of the hurdle. One gamma gives both
    the chance of rain and the amount, so there is no hurdle threshold to tune and no mismatch
    between the hurdle and amount parts. Censoring at 0 mm instead of 0.1 mm didn't fit.
    """

    def priors(self) -> dict:
        # Predictors: log1p(total_precipitation_surface) and precipitable_water_atmosphere (standardized).
        return {
            "prior_alpha_mu": -1.0,  # HRRR dry, average moisture: latent mean ~0.37 mm (e^-1)
            "prior_alpha_sigma": 1.0,  # 1 sd spans a latent mean of ~0.14-1 mm
            # 1 sd range: forecast coef 0.5-1.5 (a 1 mm forecast multiplies the mean by 1.4-2.8), moisture coef 0-1 (1-2.7x per sd)
            "prior_beta_mu": [1.0, 0.5],
            "prior_beta_sigma": [0.5, 0.5],
            "prior_spread_mu": 0.0,  # c median 1 (sd = sqrt of the mean), 1 sd range ~0.37-2.7
            "prior_spread_sigma": 1.0,
            "prior_shift_mu": -1.0,  # shift median ~0.37 mm, 1 sd range ~0.14-1 mm
            "prior_shift_sigma": 1.0,
        }

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        return self.filter_focal_lead_time(self.filter_focal_cell(X))

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        return dict(
            **flat.stan_data,
            censor=CENSOR_MM,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )
