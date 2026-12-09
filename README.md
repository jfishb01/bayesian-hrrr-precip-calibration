# Bayesian HRRR Precipitation Calibration

This project uses Bayesian models to turn NOAA's single-member HRRR precipitation forecast into a calibrated forecast ensemble for a small, flash-flood-prone Vermont watershed (Ranch Brook). Models are fit in Stan against MRMS radar observations and compared with raw HRRR and climatology. The current stage (v0) models a single grid cell at a 12-hour lead time.

The full write-up (data, model, checks, results, and limitations) is in [report.md](./report.md). The current best model and every version's scores are in the [Model Versions](#model-versions) table below.

# Model Versions

This table is generated from [results/notes.yaml](results/notes.yaml) and each run's scores, so edit those instead of the table. Scores are domain-level validation scores (a lower score is better). Each group of versions is scored on its own set of cells and lead times, so only compare a version against its own group's HRRR baseline and siblings. Do not compare against versions in other groups.

Model versions are categorized as follows:

- **v0.***: Models for a single cell at a single lead time (current stage)
- **v1.***: Models for a single cell at all lead times (future work)
- **v2.***: Models for all cells at a single lead time (future work)
- **v3.***: Models for all cells at all lead times (future work)
- **v4+.***: Any significant model re-work for follow-up improvements (future work)

<!-- results:start -->
| Version | Description | Brier | CRPS (mm) | Takeaways | Reports |
| --- | --- | --- | --- | --- | --- |
| [**v0**](results/v0/) | **Single cell, 12 h lead time** |  |  | v0.7 is currently the recommended model; v0.5 has a slightly better Brier score |  |
| *HRRR baseline* | *Raw HRRR forecast on the v0 scoring set* | *0.121* | *0.546* |  |  |
| [v0.0](results/v0.0/validation.md) | Lognormal model of precipitation quantity | 0.0995 | 0.309 | Precipitation forecasts are poorly calibrated (see exceedance calibration plots) | [validation](results/v0.0/validation.md) · [prior](results/v0.0/prior.md) |
| [v0.1](results/v0.1/validation.md) | Hurdle model: will it rain and if so, how much? | 0.0958 | 0.289 | Reasonably well calibrated for a single cell and lead time, but over-predicts heavy-rain frequency and magnitude. v0.5 shows this came from fitting the amount above the rain threshold | [validation](results/v0.1/validation.md) · [prior](results/v0.1/prior.md) |
| [v0.2](results/v0.2/validation.md) | Hurdle model without precipitable water as a predictor | 0.108 | 0.304 | Same issues as v0.1 and scores worse. Keep precipitable_water_atmosphere as a feature. | [validation](results/v0.2/validation.md) · [prior](results/v0.2/prior.md) |
| [v0.3](results/v0.3/validation.md) | Hurdle model with spread allowed to vary with the HRRR precipitation forecast | 0.0956 | 0.274 | Improves upon the v0.1 model but still has a tendency to overpredict the frequency and magnitude of heavy-rain events. v0.4 shows the gain was making up for the threshold subtraction | [validation](results/v0.3/validation.md) · [prior](results/v0.3/prior.md) |
| [v0.4](results/v0.4/validation.md) | Modifies v0.3 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold | 0.096 | 0.268 | Scores better than v0.3 and improves upon the extent of overprediction at the extremes. The parameter for spread varying with the HRRR forecast is centered near 0 which suggests it can be removed. | [validation](results/v0.4/validation.md) · [prior](results/v0.4/prior.md) |
| [v0.5](results/v0.5/validation.md) | Modifies v0.1 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold (simplified version of v0.4 without the varying spread) | 0.0956 | 0.266 | Best scores so far, matching v0.4 with a simpler model. Still has some heavy-rain overprediction, but beats out HRRR | [validation](results/v0.5/validation.md) · [prior](results/v0.5/prior.md) |
| [v0.6](results/v0.6/validation.md) | Modifies v0.5 to raise the rain threshold from 0.1 mm to 0.5 mm (the lognormal is not truncated at the threshold) | 0.101 | 0.258 | Better CRPS and heavy-rain CRPS than v0.5, with a narrower spread (sigma 0.75 vs 1.05) and far fewer unrealistically large amounts. Brier is slightly worse because hours with 0.1-0.5 mm are now forecast as no rain. Truncating the lognormal at 0.5 mm widened the spread and scored worse | [validation](results/v0.6/validation.md) · [prior](results/v0.6/prior.md) |
| [v0.7](results/v0.7/validation.md) | Modifies v0.6 to widen the priors on the rain amount intercept and coefficients | 0.101 | 0.255 | Slightly better CRPS and heavy-rain CRPS than v0.6. The v0.6 prior on the HRRR forecast coefficient sat ~3 sd from its posterior. Gamma and Weibull amounts, with and without truncation, scored no better than the lognormal, and truncated gamma failed to fit | [validation](results/v0.7/validation.md) · [prior](results/v0.7/prior.md) |
| [v0.8](results/v0.8/validation.md) | Censored shifted gamma (Scheuerer & Hamill 2015) in place of the hurdle: one distribution for both the chance of rain and the amount, censored at 0.1 mm | 0.0975 | 0.268 | Best Brier since v0.5 and well calibrated, with heavy-rain counts close to observed and no unrealistically large amounts (max draw ~51 mm). CRPS is slightly worse than v0.7. No hurdle threshold to tune and no hurdle/amount mismatch. Robust to the censor (0.05-0.25 mm change CRPS by < 0.002 mm); censoring at 0 mm didn't fit | [validation](results/v0.8/validation.md) · [prior](results/v0.8/prior.md) |
<!-- results:end -->

# Design

Each run of `model_harness.py` follows the same Bayesian workflow, so every model version is evaluated the same way. Settings shared by all versions (study area, focal cell, lead time, training and validation windows, seed) live in `model_config.py`.

1. **Data.** `ingestion/` pulls HRRR forecasts and MRMS observations (via dynamical.org) for the watershed plus a buffer, caches them locally, and regrids MRMS onto HRRR's 3km grid.
2. **Model.** Each version is a folder in `models/` (e.g. `models/v0.5/`) with one Stan file and one Python subclass of `PrecipitationForecastModel` that supplies its priors, its Stan inputs, and the forecasts it uses. The base class in `models/base_model.py` handles selecting the focal cell and lead time, transforming predictors, flattening the data for Stan, and turning posterior draws back into a forecast ensemble.
3. **Prior predictive check.** `--use-prior-predictive` samples from the priors alone and scores the simulated data against the training window.
4. **Fit and validate.** By default the model is fit on the training window (summer 2024) and its posterior predictive draws are scored on the validation window (July 2023).
5. **Scoring.** The model's draws, raw HRRR, and a climatology ensemble are scored on the same forecasts with the Brier score, CRPS, and a heavy-rain threshold-weighted CRPS, along with calibration, reliability, heavy-rain count, and posterior plots.
6. **Report.** Each run writes its report, scores, and figures to `results/<version>/`, and `results.py` rebuilds the [results index](results/README.md) and the Model Versions table above. Each version's description and takeaway are written by hand in `results/notes.yaml`.

`utils/install_cmdstan.py` installs CmdStan (see Installation).

# Running the code

## Installation

This project's python environment and dependencies are managed through `uv`. Activate the project's virtual environment and install all necessary dependencies by running the following script. Note that this has only been tested on macOS.

`./start_env.sh && source .venv/bin/activate && python utils/install_cmdstan.py`

Download [VT_USGS_Streamgage_Layers.zip](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa) (see the **Attached Files** dropdown) and unzip it so the shapefiles sit in `data/VT_USGS_Streamgage_Layers/`, i.e. `data/VT_USGS_Streamgage_Layers/VT_USGS_Streamgage_Watersheds.shp` exists.

## Running a model

Model versions are directories in `models/` (e.g. `v0.0`). Run a model with:

```bash
python model_harness.py -m <model_version>  # where <model_version> is of the form v0.0
```

If this is the very first time you are running a model, you may need to download the source weather data first (this is in addition to the watershed shapefiles in the **Installation** step). Add the `--download` flag to do this. Data that already exists is skipped, so there is minimal cost to including it.

```bash
python model_harness.py -m <model_version> --download
```

By default a run scores the validation window (`validation.md`). To run the prior predictive check instead (`prior.md`), use:

```bash
python model_harness.py -m <model_version> --use-prior-predictive
```

Descriptions and takeaways for each version live in [results/notes.yaml](results/notes.yaml). After editing it, rebuild the index without refitting:

```bash
python model_harness.py --index-only
```

# Data sources

Data for HRRR forecasts and MRMS observations are from NOAA NWS NCEP, processed by [dynamical.org](https://dynamical.org) (CC-BY-4.0). Watershed boundaries are from USGS ([ScienceBase](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa)).
