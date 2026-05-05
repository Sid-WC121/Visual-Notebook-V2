"""Schema inspection utilities used by the dialog builder.

The dialog builder needs three things from the current state's `LazyFrame`:
  1. The list of columns and their `ColumnType` (to filter options in
     `Select` widgets — e.g. only show numeric columns for a histogram).
  2. Per-column stats (min/max for numeric and temporal columns; distinct
     values for categorical columns) to populate `RangeSlider` /
     `DateRangeSlider` / `MultiSelect` widget bounds.

Both helpers operate on a `LazyFrame` and only materialise the minimum
necessary — `schema` is free, stats trigger a small targeted `collect()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Any

import polars as pl

from visual_notebook.data.types import ColumnType, classify

# Cap on the number of distinct values returned for a categorical column.
# Above this, a `MultiSelect` becomes unusable; the UI should fall back to
# a free-text "contains" filter. Kept here so both data and ui layers agree.
MAX_DISTINCT_VALUES = 50


@dataclass(frozen=True)
class ColumnStats:
    """Summary stats for a single column.

    Exactly which fields are populated depends on `column_type`:
      - NUMERIC / TEMPORAL: `min` and `max`.
      - CATEGORICAL / BOOLEAN: `distinct_values` (capped at
        `MAX_DISTINCT_VALUES`) and `distinct_truncated`.
      - OTHER: nothing meaningful — only `column_type` and `null_count`.
    """

    column: str
    column_type: ColumnType
    null_count: int
    min: Any | None = None
    max: Any | None = None
    distinct_values: tuple[Any, ...] | None = None
    distinct_truncated: bool = False


def infer_schema(lf: pl.LazyFrame) -> dict[str, ColumnType]:
    """Return the `LazyFrame`'s schema as a `{column: ColumnType}` map.

    Reads `lf.collect_schema()` (no data scan) and classifies each dtype.
    """
    schema = lf.collect_schema()
    return {name: classify(dtype) for name, dtype in schema.items()}


def column_stats(lf: pl.LazyFrame, column: str) -> ColumnStats:
    """Compute summary stats for a single column.

    Triggers exactly one `collect()` on a tiny aggregate query. For
    categorical columns the distinct values are sorted and capped at
    `MAX_DISTINCT_VALUES`.
    """
    schema = lf.collect_schema()
    if column not in schema:
        raise KeyError(f"Column not in schema: {column!r}")

    dtype = schema[column]
    ctype = classify(dtype)
    col = pl.col(column)

    if ctype in (ColumnType.NUMERIC, ColumnType.TEMPORAL):
        row = lf.select(
            col.min().alias("min"),
            col.max().alias("max"),
            col.null_count().alias("nulls"),
        ).collect().row(0, named=True)
        return ColumnStats(
            column=column,
            column_type=ctype,
            null_count=int(row["nulls"]),
            min=_unwrap_temporal(row["min"]),
            max=_unwrap_temporal(row["max"]),
        )

    if ctype in (ColumnType.CATEGORICAL, ColumnType.BOOLEAN):
        distinct_lf = (
            lf.select(col)
            .drop_nulls()
            .unique()
            .sort(column)
            .limit(MAX_DISTINCT_VALUES + 1)
        )
        values = distinct_lf.collect().get_column(column).to_list()
        truncated = len(values) > MAX_DISTINCT_VALUES
        if truncated:
            values = values[:MAX_DISTINCT_VALUES]
        nulls = lf.select(col.null_count().alias("n")).collect().item()
        return ColumnStats(
            column=column,
            column_type=ctype,
            null_count=int(nulls),
            distinct_values=tuple(values),
            distinct_truncated=truncated,
        )

    nulls = lf.select(col.null_count().alias("n")).collect().item()
    return ColumnStats(column=column, column_type=ctype, null_count=int(nulls))


def _unwrap_temporal(value: Any) -> Any:
    """Pass-through for non-temporal values; identity for temporal ones.

    Polars already returns native `date` / `datetime` / `time` objects
    from `.row()`, so this is a placeholder to make the conversion site
    explicit and easy to extend if Bokeh's `DateRangeSlider` ever needs
    a different format.
    """
    if isinstance(value, (date, datetime, time)):
        return value
    return value
