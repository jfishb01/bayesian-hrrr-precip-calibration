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

Model performance outputs are all written to a `report_*` file in the corresponding `models/<version>` directory. The default behavior is to evaluate performance metrics against the validation period. If you would like to generate performance metrics against the prior predictive instead, use the command:

```bash
python model_harness.py -m <model_version> --use-prior-predictive
```

# Project Architecture

- `model_harness.py` is the application entrypoint. You provide it with a model version and it runs the model code and adds the performance results to a markdown file in the model directory.

- `model_config.py` contains configuration parameters to provide to the modeling code. This is used to change the training and validation windows or study area.

- `models/` is a directory containing all of the model versions that are available to be run. They iteratively build off of one another in terms of model concepts, but can be run starting at any version and in any order. There are no restrictions on model or stan file names, but there can only be one python file and stan model per model version directory.

- `models/base_model.py` contains an abstract base class for an executable model. Much of the data loading and transformation logic is all contained within this file.

- `ingestion/` contains all of the logic for pulling HRRR and MRMS data, extracting the relevant geometries, and reshaping data to the same spatial and temporal resolutions

# Model Versions

Scores are domain-level validation scores (a lower score is better). Each group of versions is scored on its own set of cells and lead times, so only compare a version against its own group's HRRR baseline and siblings. Do not compare against versions in other groups.

| Version | Description | Brier | CRPS (mm) | Takeaways |
| --- | --- | --- | --- | --- |
| **v0** | **Single cell, 12 h lead time** | | | v0.1 is best performing |
| *HRRR baseline* | *Raw HRRR forecast on the v0 scoring set* | *0.121* | *0.546* | |
| v0.0 | Lognormal model of precipitation quantity | 0.0995 | 0.309 | Exceedance calibration is poor |
| v0.1 | Hurdle model: will it rain and if so, how much? | 0.0958 | 0.289 | Reasonably well calibrated for a single cell and lead time|
| v0.2 | Hurdle model without precipitable water as a predictor | 0.108 | 0.304 | Similar to v0.1 but slightly worse |
