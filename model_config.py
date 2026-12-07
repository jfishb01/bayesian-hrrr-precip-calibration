"""Experiment configuration shared by every model version: what to model, where, and when.

Settings about the data sources and the download cache live in ingestion/constants.py.
"""

from datetime import datetime

from ingestion import constants

# Target watershed, by its human-readable name (a key of constants.WATERSHED_SITE_NOS; also
# the name of its cache directory). Code selects the watershed by site number.
TARGET_WATERSHED = "ranch_brook"
TARGET_WATERSHED_SITE_NO = constants.WATERSHED_SITE_NOS[TARGET_WATERSHED]
# HRRR cells loaded around the watershed; must be <= constants.CACHE_BUFFER_CELLS.
BUFFER_CELLS = constants.CACHE_BUFFER_CELLS

# HRRR cell (projected x, y center) covering the largest share of Ranch Brook (~54% of 9.7 km2).
FOCAL_CELL_XY = (1946479.9, 932693.8)
FOCAL_LEAD_TIME = 12  # hours
LEAD_TIMES = range(
    1, constants.HRRR_MAX_LEAD_HOURS + 1
)  # 1-18 h; lead 0 has no accumulation

# Experiment windows. Naive datetimes in UTC, matching the timezone-naive datetime64
# coordinates in the cached data.
TRAIN_WINDOW_START = datetime(2024, 6, 1)
TRAIN_WINDOW_END = datetime(2024, 8, 31)
VALIDATION_WINDOW_START = datetime(2023, 7, 1)
VALIDATION_WINDOW_END = datetime(2023, 7, 31)
# Valid-time window shown in the focal cell plot (end exclusive, so Jul 10-17). Ignored when
# the plotted data doesn't cover it, e.g. prior predictive runs on the training window.
FOCAL_PLOT_START = datetime(2023, 7, 10)
FOCAL_PLOT_END = datetime(2023, 7, 18)

SEED = 6300  # every random step in the harness (sampling, generated quantities, randomized PIT)

RAIN_THRESHOLD_MM = (
    0.1  # hourly accumulation at or above this counts as "rain" (a wet hour)
)
# Hourly accumulation above this counts as heavy rain: the standard 0.3 in/h definition.
HEAVY_RAIN_THRESHOLD_MM = 7.6
