import numpy as np
from pandera.typing.xarray import Dataset

import model_config
from datatypes import ForecastVariables
from models.base_model import FlatData, PrecipitationForecastModel


class ModelV02(PrecipitationForecastModel):
    """v0.1's hurdle model without precipitable water: HRRR's forecast precipitation is the only
    predictor in both the wet/dry part and the wet-hour amount part."""

    def priors(self) -> dict:
        # Predictor: log1p(total_precipitation_surface).
        # Priors are weakly informative. With this much data, the data drives the posterior, not the priors.
        return {
            # Reuse the same priors as v0.1, just without the precipitable_water_atmosphere terms
            "prior_alpha_mu_hurdle": -3,
            "prior_alpha_sigma_hurdle": 1,
            "prior_beta_mu_hurdle": [3],
            "prior_beta_sigma_hurdle": [3],
            "prior_alpha_mu_amount": -1.0,
            "prior_alpha_sigma_amount": 1.0,
            "prior_beta_mu_amount": [1.0],
            "prior_beta_sigma_amount": [0.25],
            "prior_sigma": 1.5,
        }

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        return self.filter_focal_lead_time(self.filter_focal_cell(X))

    def transform_parameters(
        self, X: Dataset[ForecastVariables], X_reference: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        """Keep only log1p of HRRR's forecast precipitation; flatten uses every remaining variable
        as a predictor, so dropping precipitable water here removes it from the model.
        """
        return X[["total_precipitation_surface"]].assign(
            total_precipitation_surface=np.log1p(X["total_precipitation_surface"])
        )

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        return dict(
            **flat.stan_data,
            rain_threshold=model_config.RAIN_THRESHOLD_MM,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )
