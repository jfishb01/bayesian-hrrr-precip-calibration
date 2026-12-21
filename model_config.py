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
# Leads fitted by a quick test (--quick): the short-lead problem case and the v0 setting
QUICK_LEAD_TIMES = (1, 12)  # hours
# v2: side of the square block of cells fitted, centred on the focal cell (odd)
BLOCK_CELLS = 5
# Block fitted by a v2 quick test (--quick). Not exact, since v2 pools across cells
QUICK_BLOCK_CELLS = 3
LEAD_TIMES = range(
    1, constants.HRRR_MAX_LEAD_HOURS + 1
)  # 1-18 h; lead 0 has no accumulation

# Experiment windows: lists of (start, end), naive datetimes in UTC matching the
# timezone-naive datetime64 coordinates in the cached data. Summers only (Jun-Aug), and only
# 2021 on so every year uses HRRRv4 and MRMS v12.
def _summer(year):
    return (datetime(year, 6, 1), datetime(year, 8, 31, 23))


TRAIN_WINDOWS = [_summer(y) for y in (2021, 2022, 2023)]
VALIDATION_WINDOWS = [_summer(2024)]
# Held out: score here only once model choices are final.
TEST_WINDOWS = [_summer(2025), _summer(2026)]
# Valid-time window shown in the focal cell plot (end exclusive): the July 2024 flood.
# Ignored when the plotted data doesn't cover it, e.g. prior predictive runs.
FOCAL_PLOT_START = datetime(2024, 7, 8)
FOCAL_PLOT_END = datetime(2024, 7, 15)

# Most cores a fit uses. Running all 16 for hours made the Mac throttle itself for heat (CPU
# speed cut to 20%), which is slower than leaving some idle.
MAX_CORES = 12

SEED = 6300  # every random step in the harness (sampling, generated quantities)
# CmdStan release every fit uses; utils/install_cmdstan.py installs it. Draws for a given seed
# can change between releases, so pin it for exact reproducibility.
CMDSTAN_VERSION = "2.40.0"

RAIN_THRESHOLD_MM = (
    0.1  # hourly accumulation at or above this counts as "rain" (a wet hour)
)
# Hourly accumulation above this counts as heavy rain: the standard 0.3 in/h definition.
HEAVY_RAIN_THRESHOLD_MM = 7.6
