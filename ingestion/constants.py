from pathlib import Path
from typing import NamedTuple


class Watershed(NamedTuple):
    """A watershed's polygon (the row of `shapefile` where `id_column == id`) and cache size."""

    shapefile: str
    id_column: str
    id: str
    # HRRR cells cached around the polygon; loads can use any buffer up to this. Changing it
    # means a new cache directory (re-download).
    cache_buffer_cells: int


STREAMGAGE_SHAPEFILE = (
    "data/VT_USGS_Streamgage_Layers/VT_USGS_Streamgage_Watersheds.shp"
)
# The gauges themselves, with the same IDs
STREAMGAGE_POINTS_SHAPEFILE = (
    "data/VT_USGS_Streamgage_Layers/VT_USGS_Streamgage_PourPoints.shp"
)
# A directory holding a single shapefile, which geopandas reads directly.
HUC8_SHAPEFILE = "data/VT_HUC8_Subbasins"

# Keyed by human-readable name, which is also the name of the watershed's cache directory.
WATERSHEDS = {
    "ranch_brook": Watershed(STREAMGAGE_SHAPEFILE, "site_no", "04288230", 40),
    # The whole Winooski River basin, which contains Ranch Brook.
    "winooski_river_basin": Watershed(HUC8_SHAPEFILE, "huc8", "04300103", 100),
}

# NOAA HRRR forecasts and NOAA MRMS, repackaged as Icechunk/Zarr by dynamical.org (CC-BY-4.0).
HRRR_FORECAST_ID = "noaa-hrrr-forecast-18-hour-virtual"
MRMS_ID = "noaa-mrms-conus-analysis-hourly"
HRRR_MAX_LEAD_HOURS = 18

HRRR_CELL_SIZE_M = 3000.0  # HRRR grid spacing


def cache_dir(watershed: str) -> Path:
    """One cache per watershed: <cache_dir>/hrrr_grid.zarr, forecast/<var>/<day>.zarr, mrms/<var>/<day>.zarr"""
    return Path("data/hrrr") / watershed


def gif_dir(watershed: str) -> Path:
    return Path("data/gifs") / watershed


# Extra margin (degrees) of native MRMS pixels cached around the HRRR cache grid.
MRMS_MARGIN_DEG = 0.05
# Native MRMS pixels drawn around the HRRR cells when not regridding (lat, lon degrees).
NATIVE_MRMS_PAD_DEG = (0.03, 0.04)

# HRRR: total_precipitation_surface is the precipitation in the hour ending at the
# valid time, kg m-2 (= mm); NaN at lead 0. precipitable_water_atmosphere is
# instantaneous and is a real analysis at lead 0.
HRRR_VARS = ["total_precipitation_surface", "precipitable_water_atmosphere"]

# How to animate each HRRR variable. "analysis" is the lead-0 "truth" frame:
# "mrms" (MRMS observed precipitation) or "hrrr" (the HRRR run's own lead-0 field,
# only meaningful for instantaneous variables). zero_based=True starts the color
# scale at 0; otherwise it spans the data's min-max.
HRRR_VAR_SPECS = {
    "total_precipitation_surface": dict(
        short="precip",
        label="Precipitation in previous hour (mm)",
        cmap="Blues",
        analysis="mrms",
        zero_based=True,
    ),
    "precipitable_water_atmosphere": dict(
        short="pwat",
        label="Precipitable water (mm)",
        cmap="YlGnBu",
        analysis="hrrr",
        zero_based=False,
    ),
}

# MRMS: average precipitation rate over the hour ending at `time`, mm/s. Best available:
# gauge-corrected pass 2, falling back to pass 1, then radar only. This is the observed
# "truth" (lead 0).
MRMS_VARS = ["precipitation_surface"]
# Radar-only hourly MRMS is out within minutes of the hour, so it is what a forecaster would
# actually have at HRRR init time (pass 2 lags ~2 h). Use it, not MRMS_VARS, for predictors.
MRMS_PREDICTOR_VARS = ["precipitation_radar_only_surface"]
