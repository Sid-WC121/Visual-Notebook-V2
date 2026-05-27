"""Single conditions used by filter_range / case_when / derive_conditional_value.

Builds the Polars `Expr` for one row of a comparison form
(`column OP value` or `column OP column`).
"""

from __future__ import annotations

from typing import Any

import polars as pl

from .literals import parse_for_dtype
from .schema import require_column


def comparison_expr(
    lf: pl.LazyFrame,
    column: str,
    operator: str,
    value: Any,
    *,
    right_column: str | None = None,
    max_value: Any = None,
) -> pl.Expr:
    """Build the Polars expression for a single comparison row.

    `right_column` switches the right-hand side to a column reference
    (auto-cast to the left's dtype if needed). `max_value` is used by
    the `between` operator.
    """
    schema = lf.collect_schema()
    require_column(schema, column)
    left = pl.col(column)
    dtype = schema[column]

    if right_column:
        require_column(schema, right_column, "Comparison field")
        right = pl.col(right_column)
        if str(schema[right_column]) != str(dtype):
            right = right.cast(dtype, strict=False)
    else:
        right = pl.lit(parse_for_dtype(value, dtype))

    if operator == "between":
        if right_column:
            raise ValueError("'Between' needs typed values, not another field.")
        low = parse_for_dtype(value, dtype)
        high = parse_for_dtype(max_value, dtype)
        try:
            if low > high:
                low, high = high, low
        except TypeError:
            pass
        return (left >= pl.lit(low)) & (left <= pl.lit(high))
    if operator == "=":
        return left == right
    if operator == "!=":
        return left != right
    if operator == ">":
        return left > right
    if operator == ">=":
        return left >= right
    if operator == "<":
        return left < right
    if operator == "<=":
        return left <= right
    raise ValueError(f"Unknown comparison: {operator!r}")


def build_condition_expr(lf: pl.LazyFrame, cond: dict) -> pl.Expr:
    """Build a comparison expr from a `{column, operator, value}` dict.

    Used by case_when-style ops.
    """
    column = (cond.get("column") or "").strip()
    if not column:
        raise ValueError("Each condition needs a column.")
    operator = (cond.get("operator") or "=").strip()
    raw_value = cond.get("value")
    return comparison_expr(lf, column, operator, raw_value)
