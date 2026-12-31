"""What a model version needs so the app can forecast the whole Winooski basin with it.

A version inherits from BasinModel as well as its base model, and keeps the list of its cells in
models/<version>/cells.csv and its fits in results/<version>/fit/lead<h>/. One that builds on an
earlier basin version inherits all of this and overrides only what it changes.
"""

import json
from abc import ABC, abstractmethod
from pathlib import Path

import cmdstanpy
import numpy as np
import pandas as pd
import xarray as xr

import results


def lead_dir(version: str, h: int) -> Path:
    return results.version_dir(version) / "fit" / f"lead{h}"


class BasinModel(ABC):
    parameters: list[str]  # Stan variables the forecasts need
    # rho carries the latent field from one lead hour to the next. Set by set_dependence
    rho: float

    def load_cells(self) -> None:
        """Every HRRR cell touching the basin. height_m is HRRR's terrain height, share is how much
        of the cell is in the basin, inside is whether its centre is, and fitted marks the cells
        fitted."""
        self.cells = pd.read_csv(self.model_dir() / "cells.csv", float_precision="round_trip")
        self.fitted = np.flatnonzero(self.cells.fitted)

    def saved_params(self, h: int) -> dict:
        """One lead's posterior draws, each (draws, ...)."""
        chains = sorted(lead_dir(self.model_dir().name, h).glob("*_[1-4].csv"))
        if len(chains) != 4:
            raise FileNotFoundError(f"Expected 4 chains for lead {h} h, found {len(chains)}")
        fit = cmdstanpy.from_csv([str(p) for p in chains])
        return {k: fit.stan_variable(k) for k in self.parameters}

    def saved_scale(self, h: int) -> tuple:
        """The mean and sd each predictor was standardized with."""
        with np.load(lead_dir(self.model_dir().name, h) / "scale.npz") as s:
            return s["mu"], s["sd"]

    def saved_dependence(self) -> dict:
        return json.loads((results.version_dir(self.model_dir().name) / "copula.json").read_text())

    @abstractmethod
    def set_dependence(self, dependence: dict) -> None:
        """Use the saved copula."""

    @abstractmethod
    def correlation(self, km: np.ndarray) -> np.ndarray:
        """Correlation of the latent field between cells km apart."""

    @abstractmethod
    def predictors(self, X: xr.Dataset, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """Predictors (runs, cells, predictors) at the cells centred on x, y. X is one lead's HRRR
        forecasts on (init_time, y, x), with model_config.BUFFER_CELLS around the cells."""

    @abstractmethod
    def cell_offsets(self, params: dict, z_hurdle: np.ndarray, z_amount: np.ndarray) -> dict:
        """Each cell's offsets by parameter name, (draws, 1, cells). Fitted cells keep their own and
        the rest are made from the standard normals (draws, cells), which start with self.cells."""

    @abstractmethod
    def rain(self, params: dict, F: np.ndarray, scale: tuple, u: np.ndarray) -> np.ndarray:
        """Rain in mm (draws, cells) at the quantiles u, for one run's predictors F (cells,
        predictors). params holds the offsets of the same cells."""
