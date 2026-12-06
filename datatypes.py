"""Schemas for the xarray datasets passed between the harness and the models"""

import numpy as np
import pandera.xarray as pa
from pandera.typing.xarray import Coordinate


class _DatasetModel(pa.DatasetModel):
    """DatasetModel that also enforces `pa.Field(dims=...)` on coordinates.

    pandera's class API (as of 0.36) silently drops `dims` on Coordinate fields when
    building the schema; the object API (`pa.Coordinate(dims=...)`) does enforce them.
    This copies the declared dims onto the generated coordinate schemas.
    """

    @classmethod
    def to_schema(cls):
        schema = super().to_schema()
        for name, (_, field) in cls._collect_fields().items():
            if name in schema.coords and field.dims is not None:
                schema.coords[name].dims = field.dims
        return schema


FORECAST_DIMS = ("init_time", "lead_time", "y", "x")


class ForecastVariables(_DatasetModel):
    """
    HRRR forecasts on the projected HRRR grid, from `hrrr.load_forecasts`. Every
    forecast is indexed by the run it came from (init_time), how far ahead it is
    (lead_time, 0-18 h) and the grid cell (y, x). valid_time = init_time + lead_time
    and uses hour-ending convention (accumulations refer to the preceding hour).
    """

    # mm in the hour ending at valid_time; NaN at lead 0.
    total_precipitation_surface: np.float32 = pa.Field(
        dims=FORECAST_DIMS, nullable=True, ge=0
    )
    # Instantaneous mm at valid_time; a real analysis at lead 0.
    precipitable_water_atmosphere: np.float32 = pa.Field(dims=FORECAST_DIMS, ge=0)

    init_time: Coordinate[np.datetime64]
    lead_time: Coordinate[np.timedelta64]
    valid_time: Coordinate[np.datetime64] = pa.Field(dims=("init_time", "lead_time"))
    y: Coordinate[np.float64]
    x: Coordinate[np.float64]
    latitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))
    longitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))


PREDICTION_DIMS = ("draw",) + FORECAST_DIMS


class Predictions(_DatasetModel):
    """
    A model's predictive draws of MRMS precipitation on the projected HRRR grid. Indexed like
    ForecastVariables plus a leading `draw` dimension: one draw from the predictive distribution
    per (init_time, lead_time, y, x). valid_time = init_time + lead_time and uses hour-ending
    convention (accumulations refer to the preceding hour).
    """

    # mm in the hour ending at valid_time.
    precipitation_surface: np.float32 = pa.Field(
        dims=PREDICTION_DIMS, nullable=True, ge=0
    )

    draw: Coordinate[np.int64]
    init_time: Coordinate[np.datetime64]
    lead_time: Coordinate[np.timedelta64]
    valid_time: Coordinate[np.datetime64] = pa.Field(dims=("init_time", "lead_time"))
    y: Coordinate[np.float64]
    x: Coordinate[np.float64]
    latitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))
    longitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))


class Observations(_DatasetModel):
    """
    MRMS observed precipitation regridded onto the HRRR grid, from
    `mrms.rate_to_hourly_mm(mrms.regrid_to_grid(...))`. Indexed by observation time
    (hour-ending, comparable to a forecast's valid_time) and grid cell (y, x).
    """

    # mm in the hour ending at time; NaN for cells with no valid MRMS pixels.
    precipitation_surface: np.float32 = pa.Field(
        dims=("time", "y", "x"), nullable=True, ge=0
    )

    time: Coordinate[np.datetime64]
    y: Coordinate[np.float64]
    x: Coordinate[np.float64]
    latitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))
    longitude: Coordinate[np.float32] = pa.Field(dims=("y", "x"))
