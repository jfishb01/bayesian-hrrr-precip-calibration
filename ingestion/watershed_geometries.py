"""Watershed polygons from shapefiles (VT USGS streamgage watersheds and VT HUC8 subbasins)."""

from pathlib import Path

import geopandas as gpd

from . import constants


def read_watersheds(path: str | Path) -> gpd.GeoDataFrame:
    """Every watershed polygon in the shapefile at `path`."""
    return gpd.read_file(path)


def select_watershed(
    watersheds: gpd.GeoDataFrame, column: str, value
) -> gpd.GeoDataFrame:
    """The rows of `watersheds` where `column == value` (e.g. column="huc8")."""
    match = watersheds[watersheds[column] == value]
    if match.empty:
        raise ValueError(f"No watershed with {column} == {value!r}")
    return match


def load_watershed(name: str) -> gpd.GeoDataFrame:
    """The polygon of a watershed listed in constants.WATERSHEDS."""
    w = constants.WATERSHEDS[name]
    return select_watershed(read_watersheds(w.shapefile), w.id_column, w.id)
