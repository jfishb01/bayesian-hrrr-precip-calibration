"""Define the python interface that all model versions must implement"""

import importlib.util
import inspect
import os
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Tuple, TypeVar

import numpy as np
import pandas as pd
import xarray as xr
import cmdstanpy
from cmdstanpy import CmdStanMCMC, CmdStanModel
from pandera.typing.xarray import Dataset

import model_config
from ingestion import constants, watershed_geometries, hrrr, mrms
from datatypes import (
    FORECAST_DIMS,
    PREDICTION_DIMS,
    ForecastVariables,
    Observations,
    Predictions,
)

# Use the pinned CmdStan, not whichever release is newest in ~/.cmdstan.
cmdstanpy.set_cmdstan_path(
    str(Path.home() / ".cmdstan" / f"cmdstan-{model_config.CMDSTAN_VERSION}")
)

MODELS_DIR = Path(__file__).resolve().parent

# Any of X (ForecastVariables), y (Observations) or predictive draws (Predictions), or one of
# their variables as a DataArray.
XarrayData = TypeVar("XarrayData", xr.Dataset, xr.DataArray)


def _single_file(directory: Path, pattern: str) -> Path:
    matches = sorted(directory.glob(pattern))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly one {pattern} in {directory}, found {[m.name for m in matches]}"
        )
    return matches[0]


def _to_stan_index(values: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """1-based position of each value in a sorted grid (Stan indexing). Raises if any value is off the grid."""
    pos = np.searchsorted(grid, values)
    if np.any(pos >= len(grid)) or np.any(
        grid[np.minimum(pos, len(grid) - 1)] != values
    ):
        raise ValueError("Values missing from index grid")
    return pos + 1


@dataclass
class FlatData:
    """Forecasts and observations flattened to one row per (init_time, lead_time, y, x), from
    PrecipitationForecastModel.flatten.

    stan_data holds the arrays a Stan program can declare (extra keys are ignored by CmdStan):
      N, K              rows, predictors
      X                 (N, K) predictors, columns in the order of `predictors`
      Y                 (N,) observed mm; every row has an observation
      N_lead, lead_idx  lead time of each row, over the sorted lead times present in the rows
      N_init, init_idx  forecast run of each row, over the sorted init times present in the rows
      N_valid, valid_idx observed hour of each row, over a gap-free hourly grid from the first to
                        last valid time, so neighbouring indices are always one hour apart (AR(1))
      N_cell, cell_idx  cell of each row, row-major over X's full (y, x) grid, cells without rows
                        included, so the index lines up with a spatial adjacency over the grid
    The remaining fields are the grids behind each index, for mapping parameters back to times and
    cells, plus row_index for PrecipitationForecastModel.unflatten.
    """

    stan_data: dict
    predictors: list[str]
    row_index: pd.MultiIndex  # (init_time, lead_time, y, x) of every row
    lead_times: np.ndarray
    init_times: np.ndarray
    valid_times: np.ndarray
    cells: pd.MultiIndex  # (y, x), position i is cell_idx i + 1


class PrecipitationForecastModel(ABC):
    """Base class for a model version. Each version lives in models/<version>/ with exactly one
    .py file (defining one subclass of this class) and one .stan file. A version that reuses another
    version's fits has no .stan file and overrides stan_model."""

    # True for Stan programs that parallelize within a chain (reduce_sum); they compile with
    # STAN_THREADS and get the machine's cores split across chains.
    threaded = False
    # Extra CmdStanModel.sample settings for this version (e.g. metric, adapt_delta)
    sampler_options: dict = {}
    # Start a full fit's warmup from this version's quick fit (results/<version>/fit_quick): its
    # adapted metric and step size. Saves the slow early warmup when parameter scales differ a lot.
    metric_from_quick_fit = False
    # Set by the harness for --quick runs
    is_quick = False
    # Set by the v3 harness before each simulate, so models that link leads know which draws to
    # carry on from: "train", "scored" or "second seed"
    stream = "scored"

    @staticmethod
    def from_version(model_version: str) -> "PrecipitationForecastModel":
        """Instantiate the model defined in models/<model_version>/, e.g. "v0.0".

        The module is loaded by file path, so directory names don't need to be valid Python
        package names.
        """
        model_dir = MODELS_DIR / model_version
        if not model_dir.is_dir():
            raise FileNotFoundError(f"No model directory {model_dir}")
        py_file = _single_file(model_dir, "*.py")
        spec = importlib.util.spec_from_file_location(f"models_{py_file.stem}", py_file)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = (
            module  # lets inspect.getfile find the model's directory
        )
        spec.loader.exec_module(module)
        model_classes = [
            obj
            for _, obj in inspect.getmembers(module, inspect.isclass)
            if issubclass(obj, PrecipitationForecastModel)
            and obj is not PrecipitationForecastModel
            and obj.__module__ == module.__name__
        ]
        if len(model_classes) != 1:
            raise TypeError(
                f"Expected one PrecipitationForecastModel subclass in {py_file}, found {model_classes}"
            )
        return model_classes[0]()

    @staticmethod
    def filter_focal_cell(data: XarrayData, keep_dims: bool = True) -> XarrayData:
        """Select model_config.FOCAL_CELL_XY from X, y or predictive draws (anything with x, y dims).

        keep_dims=True keeps x and y as length-1 dims; False drops them. Raises KeyError if the
        focal cell isn't within half a grid cell of any cell in `data`.
        """
        x0, y0 = model_config.FOCAL_CELL_XY
        if keep_dims:
            x0, y0 = [x0], [y0]
        return data.sel(
            x=x0, y=y0, method="nearest", tolerance=constants.HRRR_CELL_SIZE_M / 2
        )

    @staticmethod
    def filter_block(data: XarrayData, size: int) -> XarrayData:
        """Select the size x size block of cells centred on model_config.FOCAL_CELL_XY. Raises
        ValueError if the block runs off the edge of `data`'s grid."""
        if size % 2 == 0:
            raise ValueError(f"Block size must be odd, got {size}")
        x0, y0 = model_config.FOCAL_CELL_XY
        half = size // 2
        ix = int(np.abs(data.x.values - x0).argmin())
        iy = int(np.abs(data.y.values - y0).argmin())
        if min(ix, iy) < half or ix + half >= data.sizes["x"] or iy + half >= data.sizes["y"]:
            raise ValueError(f"A {size} x {size} block doesn't fit in the loaded grid")
        return data.isel(x=slice(ix - half, ix + half + 1), y=slice(iy - half, iy + half + 1))

    @staticmethod
    def filter_focal_lead_time(data: XarrayData, keep_dims: bool = True) -> XarrayData:
        """Select model_config.FOCAL_LEAD_TIME from X or predictive draws.

        keep_dims=True keeps lead_time as a length-1 dim; False drops it. Observations (y) have no
        lead_time, since one observed hour serves every lead time, so they are returned unchanged.
        To get the observations matching the focal lead time's forecasts, look them up by the
        filtered forecasts' valid_time.
        """
        if "lead_time" not in data.dims:
            return data
        lead = np.timedelta64(model_config.FOCAL_LEAD_TIME, "h")
        return data.sel(lead_time=[lead] if keep_dims else lead)

    @staticmethod
    def flatten(
        X: Dataset[ForecastVariables],
        y: Dataset[Observations],
        predictors: Optional[Sequence[str]] = None,
    ) -> FlatData:
        """Flatten forecasts and their matching observations to one row per (init_time, lead_time, y, x).

        Pass X already filtered (cells, lead times) and transformed the way the model wants it.
        Observations are matched to each forecast by valid_time. Rows with any missing predictor
        (e.g. lead 0 precipitation) are dropped. Every remaining row must have an observation
        (load_data guarantees this for lead times > 0); raises ValueError otherwise.

        predictors defaults to every data variable in X.
        """
        predictors = list(predictors) if predictors is not None else list(X.data_vars)
        ds = X[predictors].reset_coords(drop=True)
        obs = y["precipitation_surface"].sel(y=X.y, x=X.x)
        valid_time = X["valid_time"]
        # Valid times missing from the observation record come back as NaN, caught below.
        obs = obs.reindex(time=np.unique(valid_time.values)).sel(time=valid_time)
        ds["obs"] = obs.reset_coords(drop=True)

        stacked = ds.transpose(*FORECAST_DIMS).stack(row=FORECAST_DIMS)
        has_predictors = np.logical_and.reduce(
            [stacked[v].notnull().values for v in predictors]
        )
        stacked = stacked.isel(row=has_predictors)

        row_index: pd.MultiIndex = stacked.indexes["row"]
        init = row_index.get_level_values("init_time").values
        lead = row_index.get_level_values("lead_time").values
        valid = init + lead
        cell_y = row_index.get_level_values("y").values
        cell_x = row_index.get_level_values("x").values

        lead_times, init_times = np.unique(lead), np.unique(init)
        valid_times = np.arange(
            valid.min(), valid.max() + np.timedelta64(1, "h"), np.timedelta64(1, "h")
        )
        cells = pd.MultiIndex.from_product([X.y.values, X.x.values], names=["y", "x"])

        Y = stacked["obs"].values.astype(np.float64)
        n_missing = int(np.isnan(Y).sum())
        if n_missing:
            raise ValueError(
                f"{n_missing} of {len(Y)} forecast rows have no observation"
            )
        stan_data = dict(
            N=len(row_index),
            K=len(predictors),
            X=np.column_stack([stacked[v].values for v in predictors]).astype(
                np.float64
            ),
            Y=Y,
            N_lead=len(lead_times),
            lead_idx=_to_stan_index(lead, lead_times),
            N_init=len(init_times),
            init_idx=_to_stan_index(init, init_times),
            N_valid=len(valid_times),
            valid_idx=_to_stan_index(valid, valid_times),
            N_cell=len(cells),
            cell_idx=cells.get_indexer(pd.MultiIndex.from_arrays([cell_y, cell_x])) + 1,
        )
        return FlatData(
            stan_data=stan_data,
            predictors=predictors,
            row_index=row_index,
            lead_times=lead_times,
            init_times=init_times,
            valid_times=valid_times,
            cells=cells,
        )

    @staticmethod
    def unflatten(
        draws: np.ndarray, flat: FlatData, X: Dataset[ForecastVariables]
    ) -> Dataset[Predictions]:
        """Turn predictive draws over flattened rows back into Predictions on X's grid.

        draws is (n_draws, N), e.g. fit.stan_variable("Y_rep"); thin it first if N is large. Pass
        the same X that went into flatten. Forecasts dropped by flatten come back as NaN.
        """
        draws = np.asarray(draws)
        if draws.ndim != 2 or draws.shape[1] != len(flat.row_index):
            raise ValueError(
                f"Expected draws of shape (n_draws, {len(flat.row_index)}), got {draws.shape}"
            )
        rows = xr.Coordinates.from_pandas_multiindex(flat.row_index, "row")
        da = xr.DataArray(draws, dims=("draw", "row"), coords=rows).unstack("row")
        grid = X["total_precipitation_surface"].reset_coords(drop=True)
        da = da.reindex_like(grid).transpose(*PREDICTION_DIMS)
        pred = xr.Dataset(
            {"precipitation_surface": da.astype(np.float32)},
            coords={
                "draw": np.arange(draws.shape[0], dtype=np.int64),
                **{c: X[c] for c in ("valid_time", "latitude", "longitude")},
            },
        )
        return Predictions.validate(pred)

    def model_dir(self) -> Path:
        return Path(inspect.getfile(type(self))).resolve().parent

    def stan_model(self) -> CmdStanModel:
        return CmdStanModel(
            stan_file=_single_file(self.model_dir(), "*.stan"),
            cpp_options={"STAN_THREADS": True} if self.threaded else None,
        )

    @abstractmethod
    def priors(self) -> dict: ...

    @abstractmethod
    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        """The Stan data dict built from the flattened data: typically flat.stan_data with any
        model-specific adjustments, plus self.priors() and use_likelihood."""
        ...

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        """The cells and lead times this model is fitted to. Override to subset; defaults to all of X."""
        return X

    def restrict_leads(self, hours: Sequence[int]) -> None:
        """Fit and predict only these lead times (those the model already uses). With no pooling
        across leads, each kept lead gets exactly the posterior of the full fit, at a fraction of
        the cost."""
        select = self.select_forecasts

        def restricted(X):
            X = select(X)
            leads = np.array(hours, dtype="timedelta64[h]").astype(X.lead_time.dtype)
            keep = np.isin(X.lead_time.values, leads)
            if not keep.any():
                raise ValueError(f"None of the lead times {list(hours)} h are fitted by this model")
            return X.isel(lead_time=keep)

        self.select_forecasts = restricted

    def restrict_quick(self) -> None:
        """Shrink the model for a quick test (--quick). Defaults to the quick lead times; models
        that fit one lead override it (e.g. v2 fits a smaller block)."""
        self.restrict_leads(model_config.QUICK_LEAD_TIMES)

    def quick_fit_metric(self, init: dict, fit_dir: Optional[Path] = None):
        """The quick fit's adapted diagonal metric (averaged over chains) and step size, laid out
        for a fit whose parameters have the sizes in `init` (one chain's starting values). A
        parameter that is larger here, e.g. one per cell, takes the mean of its quick fit values.
        None if there's no quick fit. Assumes every parameter's unconstrained size equals its
        constrained size (true for bounded scalars, vectors and matrices)."""
        if fit_dir is None:
            fit_dir = MODELS_DIR.parent / "results" / self.model_dir().name / "fit_quick"
        csvs = sorted(Path(fit_dir).glob("*.csv"))
        if not csvs:
            return None
        metrics, steps = [], []
        for f in csvs:
            lines = f.read_text().splitlines()
            i = lines.index("# Diagonal elements of inverse mass matrix:")
            metrics.append([float(v) for v in lines[i + 1][2:].split(",")])
            steps.append(float(lines[i - 1].split("=")[1]))
        quick = np.mean(metrics, axis=0)
        header = next(line for line in lines if not line.startswith("#")).split(",")
        names = list(self.stan_model().src_info()["parameters"])
        quick_sizes = [sum(c == n or c.startswith(n + ".") for c in header) for n in names]
        if sum(quick_sizes) != quick.size:
            raise ValueError(
                f"The quick fit's metric has {quick.size} entries but its parameters have "
                f"{sum(quick_sizes)}; refit the quick fit"
            )
        out, at = [], 0
        for name, size in zip(names, quick_sizes):
            block = quick[at:at + size]
            at += size
            full = int(np.size(init[name]))
            out.append(block if full == size else np.full(full, block.mean()))
        return {"inv_metric": np.concatenate(out).tolist()}, float(np.mean(steps))

    def initial_values(self, data: dict, chains: int) -> Optional[list]:
        """Starting values for each chain of a posterior fit, given the Stan data dict, or None for
        Stan's random inits. Override when random starts can land in the wrong mode."""
        return None

    def report_sections(self) -> list[str]:
        """Extra markdown sections for the posterior report (e.g. a mode search). Defaults to none."""
        return []

    def simulate(
        self, params: dict, data: dict, rng: np.random.Generator
    ) -> Optional[np.ndarray]:
        """Predictive draws (n_draws, N) from parameter draws (name -> array with draws first) and
        a Stan data dict, or None to use the Stan program's Y_rep. Override to drop Y_rep from the
        Stan program, which then doesn't have to write every row of every draw to CSV."""
        return None

    def fit_dependence(self, params: dict, data: dict, rng: np.random.Generator) -> None:
        """Called after a posterior fit, with the training data, before any predictive draws.
        Override to estimate what simulate needs beyond the parameters (e.g. a copula's
        correlation across lead times). Defaults to nothing."""

    def _params(self, fit) -> dict:
        return {
            name: fit.stan_variable(name)
            for name in self.stan_model().src_info()["parameters"]
        }

    def _predictive_draws(self, fit, data: dict, seed: Optional[int]) -> np.ndarray:
        draws = self.simulate(self._params(fit), data, np.random.default_rng(seed))
        return fit.stan_variable("Y_rep") if draws is None else draws

    def run_prior_predictive(
        self, X: Dataset[ForecastVariables], y: Dataset[Observations], **sample_kwargs
    ) -> Tuple[CmdStanMCMC, Dataset[Predictions]]:
        """Sample from the priors alone (likelihood off) and return the fit and the prior predictive
        draws of Y_rep as Predictions, ready for the scoring functions."""
        return self._sample(X, y, use_likelihood=False, **sample_kwargs)

    def run_posterior_predictive(
        self, X: Dataset[ForecastVariables], y: Dataset[Observations], **sample_kwargs
    ) -> Tuple[CmdStanMCMC, Dataset[Predictions]]:
        """Fit the model to y and return the fit and the posterior predictive draws of Y_rep as
        Predictions, ready for the scoring functions."""
        return self._sample(X, y, use_likelihood=True, **sample_kwargs)

    def _sample(
        self,
        X: Dataset[ForecastVariables],
        y: Dataset[Observations],
        use_likelihood: bool,
        **sample_kwargs,
    ) -> Tuple[CmdStanMCMC, Dataset[Predictions]]:
        """Select, transform and flatten the data, sample the Stan model, and unflatten Y_rep.

        sample_kwargs go to CmdStanModel.sample (e.g. chains, seed, iter_sampling).
        """
        X = self.select_forecasts(X)
        flat = self.flatten(self.transform_parameters(X, X), y)
        data = self.model_inputs(flat, use_likelihood)
        if use_likelihood and "inits" not in sample_kwargs:
            inits = self.initial_values(data, sample_kwargs.get("chains", 4))
            if inits is not None:
                sample_kwargs["inits"] = inits
        if use_likelihood:
            sample_kwargs = {**self.sampler_options, **sample_kwargs}
        if (use_likelihood and self.metric_from_quick_fit and not self.is_quick
                and "metric" not in sample_kwargs and sample_kwargs.get("inits")):
            found = self.quick_fit_metric(sample_kwargs["inits"][0])
            if found is None:
                print("No quick fit found, so warmup starts from Stan's default metric")
            else:
                sample_kwargs["metric"], step = found
                sample_kwargs.setdefault("step_size", step)
                print("Warmup starts from the quick fit's metric and step size")
        if self.threaded and "threads_per_chain" not in sample_kwargs:
            chains = sample_kwargs.get("chains", 4)
            sample_kwargs["threads_per_chain"] = max(1, min(os.cpu_count() or 1, model_config.MAX_CORES) // chains)
        fit = self.stan_model().sample(data=data, **sample_kwargs)
        if use_likelihood:
            self.fit_dependence(self._params(fit), data, np.random.default_rng(sample_kwargs.get("seed")))
        draws = self._predictive_draws(fit, data, sample_kwargs.get("seed"))
        return fit, self.unflatten(draws, flat, X)

    def predict(
        self,
        fit: CmdStanMCMC,
        X_train: Dataset[ForecastVariables],
        X_new: Dataset[ForecastVariables],
        y_new: Dataset[Observations],
        seed: Optional[int] = None,
    ) -> Dataset[Predictions]:
        """Posterior predictive draws of Y_rep for new forecasts (e.g. the validation window), from a
        fit made on X_train, without refitting.

        Runs the Stan program's generated quantities with each posterior draw of the parameters
        and the new data (CmdStan's standalone generated quantities). Transformed data and
        transformed parameters are recomputed from the new data, so this works as long as the
        parameters don't depend on the data's size or rows (no per-run or per-hour effects).
        Predictors are transformed with X_train's statistics (e.g. its standardization), so new
        data is put on the scale the model was fitted on. y_new must cover the new forecasts'
        valid times: flatten requires an observation for every row, though Y_rep doesn't use it.
        seed makes the generated quantities' random draws reproducible.
        """
        X_train, X_new = self.select_forecasts(X_train), self.select_forecasts(X_new)
        flat = self.flatten(self.transform_parameters(X_new, X_train), y_new)
        data = self.model_inputs(flat, use_likelihood=True)
        if type(self).simulate is not PrecipitationForecastModel.simulate:
            return self.unflatten(self._predictive_draws(fit, data, seed), flat, X_new)
        gq = self.stan_model().generate_quantities(
            data=data,
            previous_fit=fit,
            seed=seed,
        )
        return self.unflatten(gq.stan_variable("Y_rep"), flat, X_new)

    def transform_parameters(
        self, X: Dataset[ForecastVariables], X_reference: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        """Transform the predictors in X to the form expected by the model.

        Log-transform the precipitation accumulation and standardize the precipitable water, using
        X_reference's mean and standard deviation. Pass the training forecasts as X_reference both
        when fitting (X_reference is X) and when predicting new data, so both share one scale.
        """
        pw_ref = X_reference["precipitable_water_atmosphere"]
        X_transformed = X.assign(
            total_precipitation_surface=np.log1p(X["total_precipitation_surface"])
        )
        X_transformed = X_transformed.assign(
            precipitable_water_atmosphere=(
                X["precipitable_water_atmosphere"] - float(pw_ref.mean())
            )
            / float(pw_ref.std())
        )
        return X_transformed

    def load_data(
        self,
        windows: Optional[Sequence[Tuple[object, object]]] = None,
        assume_downloaded: bool = True,
    ) -> Tuple[Dataset[ForecastVariables], Dataset[Observations]]:
        """HRRR forecasts and MRMS observations on the HRRR grid for each (start, end) in windows,
        concatenated; by default the training windows (model_config.TRAIN_WINDOWS). Pass
        model_config.VALIDATION_WINDOWS or TEST_WINDOWS for the other sets;
        assume_downloaded=False downloads anything missing first.

        Only complete runs are kept: an init_time is dropped unless every forecast valid time it
        covers has an observation (hours with missing values anywhere on the grid are dropped from
        the observations first). Every lead time then draws on the same set of runs, so
        comparisons across lead times aren't confounded by which runs happen to be available, and
        the forecasts stay rectangular over (init_time, lead_time). Lead 0 is exempt from the check:
        it has no precipitation accumulation to compare against, but its analysis values can still
        serve as predictors.
        """
        windows = model_config.TRAIN_WINDOWS if windows is None else windows
        parts = [self._load_window(s, e, assume_downloaded) for s, e in windows]
        forecasts = xr.concat([f for f, _ in parts], dim="init_time")
        observations = xr.concat([o for _, o in parts], dim="time")
        return ForecastVariables.validate(forecasts), Observations.validate(
            observations
        )

    def _load_window(self, start, end, assume_downloaded: bool):
        """load_data for one (start, end) window, unvalidated."""
        buffer_cells = model_config.BUFFER_CELLS
        start, end = pd.Timestamp(start), pd.Timestamp(end)
        cache_dir = constants.cache_dir(model_config.TARGET_WATERSHED)

        if not assume_downloaded:
            geometries = watershed_geometries.read_watersheds(
                constants.WATERSHED_SHAPEFILE
            )
            target_watershed = watershed_geometries.select_watershed(
                geometries, "site_no", model_config.TARGET_WATERSHED_SITE_NO
            )
            # Downloads always cover the cache's full buffer (fixed per cache_dir); buffer_cells
            # only crops what is loaded below.
            hrrr.download_forecasts(
                constants.HRRR_FORECAST_ID,
                target_watershed,
                start,
                end,
                constants.HRRR_VARS,
                cache_dir,
                constants.CACHE_BUFFER_CELLS,
            )
            # MRMS covers the whole cached HRRR grid plus a margin, so any buffer_cells works.
            bbox = hrrr.latlon_bbox(
                hrrr.load_grid(cache_dir, constants.CACHE_BUFFER_CELLS),
                constants.MRMS_MARGIN_DEG,
            )
            mrms.download(
                constants.MRMS_ID,
                bbox,
                start,
                end,
                constants.MRMS_VARS + constants.MRMS_PREDICTOR_VARS,
                cache_dir,
            )

        forecasts = hrrr.load_forecasts(
            cache_dir, start, end, constants.HRRR_VARS, buffer_cells
        )
        observations = mrms.rate_to_hourly_mm(
            mrms.regrid_to_grid(
                mrms.load(cache_dir, start, end, constants.MRMS_VARS),
                hrrr.load_grid(cache_dir, buffer_cells),
            )
        )

        # An hour whose file exists but has missing values anywhere on the grid counts as unobserved.
        observations = observations.dropna("time", how="any")
        checked_valid_times = forecasts["valid_time"].sel(
            lead_time=forecasts["lead_time"] > np.timedelta64(0, "h")
        )
        complete = checked_valid_times.isin(observations["time"].values).all(
            "lead_time"
        )
        return forecasts.isel(init_time=complete.values), observations
