"""Geographic bounding-box filter."""

from __future__ import annotations

import polars as pl

from .._shared import require_column
from ..base import Operation, ParamSpec


def _filter_geo_area(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    lat = p["lat_column"]
    lon = p["lon_column"]
    require_column(schema, lat, "Latitude")
    require_column(schema, lon, "Longitude")
    lat_min = float(p["lat_min"])
    lat_max = float(p["lat_max"])
    lon_min = float(p["lon_min"])
    lon_max = float(p["lon_max"])
    if lat_min > lat_max:
        lat_min, lat_max = lat_max, lat_min
    if lon_min > lon_max:
        lon_min, lon_max = lon_max, lon_min
    return lf.filter(
        (pl.col(lat) >= lat_min)
        & (pl.col(lat) <= lat_max)
        & (pl.col(lon) >= lon_min)
        & (pl.col(lon) <= lon_max)
    )


OPS: list[Operation] = [
    Operation(
        "filter_geo_area", "Keep points in area (bounding box)", "Filter", "data",
        [
            ParamSpec("lat_column", "column_geo_lat", "Latitude column"),
            ParamSpec("lon_column", "column_geo_lon", "Longitude column"),
            ParamSpec("lat_min", "number", "Lat min"),
            ParamSpec("lat_max", "number", "Lat max"),
            ParamSpec("lon_min", "number", "Lon min"),
            ParamSpec("lon_max", "number", "Lon max"),
        ],
        _filter_geo_area,
        describe=lambda p: (
            f"Area filter on ({p.get('lat_column', '?')}, {p.get('lon_column', '?')})"
        ),
    ),
]
