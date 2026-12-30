"""The watersheds the app can forecast: the Winooski River basin and the gauged ones inside it."""

import re
import warnings

import geopandas as gpd
import numpy as np
import shapely

from ingestion import constants, watershed_geometries

BASIN = "winooski_river_basin"
BASIN_NAME = "Winooski River basin"
BASIN_ID = constants.WATERSHEDS[BASIN].id
# USGS streamgages whose watersheds lie inside the basin
GAUGE_IDS = [
    "04285500", "04285800", "04286000", "04287000", "04287300", "04288000", "04288040",
    "04288225", "04288230", "04288295", "04288400", "04289000", "04289600", "04290500",
]  # fmt: skip


def _words(name: str) -> list[str]:
    """Lowercase words of a name, without the state."""
    words = re.findall(r"[a-z0-9]+", name.lower())
    return words[:-1] if words[-1:] == ["vt"] else words


def load_all() -> gpd.GeoDataFrame:
    """Name, area and polygon of every allowed watershed, indexed by ID, with the basin first."""
    basin = watershed_geometries.load_watershed(BASIN)
    gauges = watershed_geometries.read_watersheds(constants.STREAMGAGE_SHAPEFILE)
    gauges = gauges.set_index("site_no").loc[GAUGE_IDS].to_crs(basin.crs)
    # Named from the gauge points, since the watershed layer calls 04285800 (at Montpelier)
    # "at Wrightsville", the same as 04285500
    with warnings.catch_warnings():
        # About the points' geometry type, which isn't used
        warnings.filterwarnings("ignore", message="Measured")
        points = gpd.read_file(constants.STREAMGAGE_POINTS_SHAPEFILE, ignore_geometry=True)
    points = points.set_index("site_no")
    return gpd.GeoDataFrame(
        {
            "name": [BASIN_NAME, *points["site_nm"].loc[GAUGE_IDS]],
            "sq_mi": [basin["areasqkm"].sum() / 2.58999, *gauges["area_sqmi"]],
        },
        geometry=[basin.geometry.union_all(), *gauges.geometry],
        index=[BASIN_ID, *GAUGE_IDS],
        crs=basin.crs,
    )


def listing(watersheds: gpd.GeoDataFrame) -> str:
    return "\n".join(f"  {w.Index}  {w.name} ({w.sq_mi:.1f} sq mi)" for w in watersheds.itertuples())


def find(query: str, watersheds: gpd.GeoDataFrame) -> str:
    """The ID of the watershed with this ID or name. The first words of a name are enough if only
    one watershed starts with them, e.g. "Mad River"."""
    if query.strip() in watersheds.index:
        return query.strip()
    q = _words(query)
    if q in (["winooski"], ["winooski", "basin"]):
        return BASIN_ID
    names = watersheds["name"].map(_words)
    match = watersheds[[n == q for n in names]]
    if match.empty and q:
        match = watersheds[[n[: len(q)] == q for n in names]]
    if match.empty:
        raise ValueError(f"Unknown watershed {query!r}. Choose one of:\n{listing(watersheds)}")
    if len(match) > 1:
        raise ValueError(f"{query!r} matches several watersheds. Use a full name or ID:\n{listing(match)}")
    return match.index[0]


def cell_shares(watershed, crs, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Share of each HRRR cell (centred at x, y) that lies inside a one-row GeoDataFrame."""
    polygon = watershed.to_crs(crs).geometry.union_all()
    half = constants.HRRR_CELL_SIZE_M / 2
    boxes = shapely.box(x - half, y - half, x + half, y + half)
    return shapely.area(shapely.intersection(boxes, polygon)) / constants.HRRR_CELL_SIZE_M**2
