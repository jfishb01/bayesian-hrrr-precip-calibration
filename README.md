# Overview

This application calibrates HRRR precipitation forecasts against MRMS observations to generate probabilistic forecast ensembles. 

The application is both a framework for iteratively building Bayesian models as well as the modeling code itself. The model versions are all published to the `models/` directory and each model iteratively builds on prior versions in search of a best performing model. Not all subsequent versions outperform the earlier versions. A table of the model versions and their descriptions is included at the end of this document.

Details on the dataset, research question, and modeling outcomes are all specified in [report.md](./report.md) 

Data for HRRR forecasts and MRMS observations are from NOAA NWS NCEP, processed by [dynamical.org](https://dynamical.org) (CC-BY-4.0). Watershed boundaries are from USGS ([ScienceBase](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa)).

# Installation

This project's python environment and dependencies are managed through `uv`. Activate the project's virtual environment and install all necessary dependencies by running the following script. Note that this has only been tested on macOS.

`./start_env.sh && source .venv/bin/activate && python utils/install_cmdstan.py`

Download [VT_USGS_Streamgage_Layers.zip](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa) (see the **Attached Files** dropdown) and unzip it so the shapefiles sit in `data/VT_USGS_Streamgage_Layers/`, i.e. `data/VT_USGS_Streamgage_Layers/VT_USGS_Streamgage_Watersheds.shp` exists.

# Running a model

Model versions are directories specified in the `models/` directory (e.g. `v0.0`). Execute a model using the command:

```bash
python model_harness.py -m <model_version>  # where <model_version> is of the form v0.0
```

If this is the very first time you are running a model, you may need to download the source weather data first (this is in addition to the watershed shapefiles specified in the **Installation** step). This can be done with the `--download` flag. If the data already exists, the code will skip redownloading the data so there is minimal cost to including the `--download` flag.

```bash
python model_harness.py -m <model_version> --download
```

# Viewing Performance Results

Start at [results/README.md](results/README.md). It has a leaderboard per version group, links to each run's report, and pages that put the same figure from every version in a group side by side.

Each run writes its report, figures and scores to `results/<model_version>/` and rebuilds the index pages and the Model Versions table below. By default a run scores the validation window (`validation.md`). To score the prior predictive instead (`prior.md`), use:

```bash
python model_harness.py -m <model_version> --use-prior-predictive
```

Descriptions and takeaways for each version live in [results/notes.yaml](results/notes.yaml). After editing it, rebuild the index without refitting:

```bash
python model_harness.py --index-only
```

# Project Architecture

- `model_harness.py` is the application entrypoint. You provide it with a model version and it runs the model code and writes the performance results to `results/<model_version>/`.

- `model_config.py` contains configuration parameters to provide to the modeling code. This is used to change the training and validation windows or study area.

- `models/` is a directory containing all of the model versions that are available to be run. They iteratively build off of one another in terms of model concepts, but can be run starting at any version and in any order. There are no restrictions on model or stan file names, but there can only be one python file and stan model per model version directory.

- `models/base_model.py` contains an abstract base class for an executable model. Much of the data loading and transformation logic is all contained within this file.

- `results.py` builds the results index pages and the Model Versions table from each run's scores and `results/notes.yaml`.

- `results/` holds every run's reports, figures and scores, plus the generated index pages.

- `ingestion/` contains all of the logic for pulling HRRR and MRMS data, extracting the relevant geometries, and reshaping data to the same spatial and temporal resolutions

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
| [**v0**](results/v0/) | **Single cell, 12 h lead time** |  |  | v0.5 is currently the recommended model |  |
| *HRRR baseline* | *Raw HRRR forecast on the v0 scoring set* | *0.121* | *0.546* |  |  |
| [v0.0](results/v0.0/validation.md) | Lognormal model of precipitation quantity | 0.0995 | 0.309 | Precipitation forecasts are poorly calibrated (see exceedance calibration plots) | [validation](results/v0.0/validation.md) · [prior](results/v0.0/prior.md) |
| [v0.1](results/v0.1/validation.md) | Hurdle model: will it rain and if so, how much? | 0.0958 | 0.289 | Reasonably well calibrated for a single cell and lead time, but over-predicts heavy-rain frequency and magnitude. v0.5 shows this came from fitting the amount above the rain threshold | [validation](results/v0.1/validation.md) · [prior](results/v0.1/prior.md) |
| [v0.2](results/v0.2/validation.md) | Hurdle model without precipitable water as a predictor | 0.108 | 0.304 | Same issues as v0.1 and scores worse. Keep precipitable_water_atmosphere as a feature. | [validation](results/v0.2/validation.md) · [prior](results/v0.2/prior.md) |
| [v0.3](results/v0.3/validation.md) | Hurdle model with spread allowed to vary with the HRRR precipitation forecast | 0.0956 | 0.274 | Improves upon the v0.1 model but still has a tendency to overpredict the frequency and magnitude of heavy-rain events. v0.4 shows the gain was making up for the threshold subtraction | [validation](results/v0.3/validation.md) · [prior](results/v0.3/prior.md) |
| [v0.4](results/v0.4/validation.md) | Modifies v0.3 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold | 0.096 | 0.268 | Scores better than v0.3 and improves upon the extent of overprediction at the extremes. The parameter for spread varying with the HRRR forecast is centered near 0 which suggests it can be removed. | [validation](results/v0.4/validation.md) · [prior](results/v0.4/prior.md) |
| [v0.5](results/v0.5/validation.md) | Modifies v0.1 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold (simplified version of v0.4 without the varying spread) | 0.0956 | 0.266 | Best scores so far, matching v0.4 with a simpler model. Still has some heavy-rain overprediction, but beats out HRRR | [validation](results/v0.5/validation.md) · [prior](results/v0.5/prior.md) |
<!-- results:end -->
