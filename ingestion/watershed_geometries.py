"""Watershed polygons from shapefiles (e.g. the VT USGS streamgage watersheds)."""

from pathlib import Path

import geopandas as gpd


def read_watersheds(path: str | Path) -> gpd.GeoDataFrame:
    """Every watershed polygon in the shapefile at `path`."""
    return gpd.read_file(path)


def select_watershed(
    watersheds: gpd.GeoDataFrame, column: str, value
) -> gpd.GeoDataFrame:
    """The rows of `watersheds` where `column == value` (e.g. column="site_no")."""
    match = watersheds[watersheds[column] == value]
    if match.empty:
        raise ValueError(f"No watershed with {column} == {value!r}")
    return match
