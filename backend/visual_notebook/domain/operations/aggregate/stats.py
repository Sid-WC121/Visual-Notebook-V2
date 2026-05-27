"""Quick exploratory stats: value_counts + describe."""

from __future__ import annotations

import polars as pl

from .._shared import require_column
from ..base import Operation, ParamSpec


def _value_counts(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Distinct values + count + percentage for one column.
    Returns a new table replacing the current state (like a group_by)."""
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    return (
        lf.group_by(col)
          .agg(pl.len().alias("count"))
          .with_columns((pl.col("count") / pl.col("count").sum() * 100).alias("pct"))
          .sort("count", descending=True)
    )


def _summary_stats(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Polars `describe()` for all numeric columns — rows = statistic
    (count/mean/std/min/25%/50%/75%/max), cols = each numeric column.
    Non-numeric columns are dropped."""
    schema = lf.collect_schema()
    numeric_cols = [c for c, dt in schema.items() if dt.is_numeric()]
    if not numeric_cols:
        raise ValueError("No numeric columns to describe.")
    df = lf.select(numeric_cols).collect()
    return df.describe().lazy()


OPS: list[Operation] = [
    Operation(
        "value_counts", "Distinct values + counts", "Stats", "data",
        [ParamSpec("column", "column", "Column")],
        _value_counts,
        describe=lambda p: f"Value counts of {p.get('column', '?')}",
    ),
    Operation(
        "summary_stats", "Summary statistics (describe)", "Stats", "data",
        [],
        _summary_stats,
        describe=lambda p: "Summary statistics",
    ),
]
