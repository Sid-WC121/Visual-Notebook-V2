"""Column type classification used by dialogs, palette, and viz."""

from __future__ import annotations

from enum import Enum

import polars as pl


class ColumnType(str, Enum):
    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    TEMPORAL = "temporal"
    BOOLEAN = "boolean"
    GEO_LAT = "geo_lat"
    GEO_LON = "geo_lon"
    OTHER = "other"


# Suffix convention used by the `mark_as_geo` op to flag a column as a
# latitude or longitude coordinate. The map viz (and any future geo op)
# pick columns up by checking this suffix — Polars has no native concept
# of a "geographic" dtype, so we encode it in the column name.
GEO_LAT_SUFFIX = "__lat"
GEO_LON_SUFFIX = "__lon"


def classify(dtype: pl.DataType, name: str = "") -> ColumnType:
    """Map a Polars dtype + name to a `ColumnType`.

    The name is consulted only to detect geo-tagged columns (suffix
    convention). Everything else is dtype-driven.
    """
    if dtype.is_numeric():
        if name.endswith(GEO_LAT_SUFFIX):
            return ColumnType.GEO_LAT
        if name.endswith(GEO_LON_SUFFIX):
            return ColumnType.GEO_LON
        return ColumnType.NUMERIC
    if dtype == pl.Boolean:
        return ColumnType.BOOLEAN
    if dtype.is_temporal():
        return ColumnType.TEMPORAL
    if dtype in (pl.Utf8, pl.Categorical, pl.Enum):
        return ColumnType.CATEGORICAL
    return ColumnType.OTHER
