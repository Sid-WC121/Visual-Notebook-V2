"""Column type classification used by the dialog builder and viz registry.

Polars dtypes are collapsed into a small enum so that the rest of the
system can pick widgets and validate parameters without inspecting raw
Polars dtype objects everywhere.
"""

from __future__ import annotations

from enum import Enum

import polars as pl


class ColumnType(str, Enum):
    """High-level classification of a column's dtype.

    Members are strings so they round-trip cleanly through JSON / dataclass
    serialisation if a session ever needs to be persisted.
    """

    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    TEMPORAL = "temporal"
    BOOLEAN = "boolean"
    OTHER = "other"


def classify(dtype: pl.DataType) -> ColumnType:
    """Map a Polars dtype to a `ColumnType`.

    Unknown / nested dtypes fall through to `ColumnType.OTHER`.
    """
    if dtype.is_numeric():
        return ColumnType.NUMERIC
    if dtype == pl.Boolean:
        return ColumnType.BOOLEAN
    if dtype.is_temporal():
        return ColumnType.TEMPORAL
    if dtype in (pl.Utf8, pl.Categorical, pl.Enum):
        return ColumnType.CATEGORICAL
    return ColumnType.OTHER
