"""Pivot / unpivot — change table shape between long and wide forms."""

from __future__ import annotations

import polars as pl

from .._shared import require_column
from ..base import Operation, ParamSpec


def _pivot_wider(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Long → wide. Polars `pivot` is eager-only, so materialise then
    re-wrap as a LazyFrame for the rest of the chain."""
    schema = lf.collect_schema()
    index_cols = p.get("index") or []
    on_col = p.get("on")
    values_col = p.get("values")
    agg = (p.get("aggregate") or "sum").strip()
    if not index_cols:
        raise ValueError("Pivot needs at least one index column.")
    if not on_col:
        raise ValueError("Pick a column to expand (its values become new columns).")
    if not values_col:
        raise ValueError("Pick a values column.")
    require_column(schema, on_col, "Expand column")
    require_column(schema, values_col, "Values column")
    for c in index_cols:
        require_column(schema, c, "Index column")
    df = lf.collect()
    pivoted = df.pivot(
        on=on_col,
        index=list(index_cols),
        values=values_col,
        aggregate_function=agg,  # type: ignore[arg-type]
    )
    return pivoted.lazy()


def _unpivot_longer(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Wide → long. The `on` value columns are stacked into two new
    columns: `variable_name` (column name) and `value_name` (cell value).
    `index` columns are kept as-is."""
    schema = lf.collect_schema()
    index_cols = p.get("index") or []
    value_cols = p.get("on") or []
    variable_name = (p.get("variable_name") or "variable").strip() or "variable"
    value_name = (p.get("value_name") or "value").strip() or "value"
    if not value_cols:
        raise ValueError("Unpivot needs at least one column to stack.")
    for c in list(index_cols) + list(value_cols):
        require_column(schema, c)
    return lf.unpivot(
        on=list(value_cols),
        index=list(index_cols) or None,
        variable_name=variable_name,
        value_name=value_name,
    )


def _describe_pivot(p: dict) -> str:
    idx = p.get("index") or []
    idx_txt = ", ".join(idx[:3]) + (" …" if len(idx) > 3 else "")
    return (
        f"Pivot {p.get('values', '?')} by {p.get('on', '?')} "
        f"(index: {idx_txt}, {p.get('aggregate', 'sum')})"
    )


def _describe_unpivot(p: dict) -> str:
    cols = p.get("on") or []
    cols_txt = ", ".join(cols[:3]) + (" …" if len(cols) > 3 else "")
    return (
        f"Unpivot {{{cols_txt}}} → "
        f"{p.get('variable_name', 'variable')}/{p.get('value_name', 'value')}"
    )


OPS: list[Operation] = [
    Operation(
        "pivot_wider", "Pivot (long → wide)", "Reshape", "data",
        [
            ParamSpec("index", "columns_multi", "Index — group key(s) kept as rows"),
            ParamSpec("on", "column", "Expand — values become new columns"),
            ParamSpec("values", "column", "Values — go into cells"),
            ParamSpec(
                "aggregate", "enum", "Aggregation",
                options=["sum", "mean", "min", "max", "first", "last", "count"],
                default="sum",
            ),
        ],
        _pivot_wider,
        describe=_describe_pivot,
    ),
    Operation(
        "unpivot_longer", "Unpivot (wide → long)", "Reshape", "data",
        [
            ParamSpec("index", "columns_multi", "Index — columns kept as-is"),
            ParamSpec("on", "columns_multi", "Columns to stack into rows"),
            ParamSpec("variable_name", "text", "New variable column name", default="variable"),
            ParamSpec("value_name", "text", "New value column name", default="value"),
        ],
        _unpivot_longer,
        describe=_describe_unpivot,
    ),
]
