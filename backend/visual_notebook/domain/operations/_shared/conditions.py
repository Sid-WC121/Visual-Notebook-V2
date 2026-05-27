"""Single conditions and AND/OR group expressions.

These build the Polars `Expr` for one row of a comparison form
(`column OP value` or `column OP column`) and for the nested
`(c1 AND c2 …) OR (c3 …)` structure used by `filter_composite`.

Shared by `filter_range`, `filter_composite`, and `derive_conditional_value`.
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

    Used by the composite-filter builder and case_when-style ops.
    """
    column = (cond.get("column") or "").strip()
    if not column:
        raise ValueError("Each condition needs a column.")
    operator = (cond.get("operator") or "=").strip()
    raw_value = cond.get("value")
    return comparison_expr(lf, column, operator, raw_value)


def build_groups_expr(lf: pl.LazyFrame, groups: list) -> pl.Expr:
    """Compose `(c1 AND c2 …) OR (c3 AND c4 …) OR …` from `Condition[][]`.

    Used by `filter_composite`.
    """
    group_exprs: list[pl.Expr] = []
    for group in groups or []:
        conds = list(group or [])
        if not conds:
            continue
        and_expr: pl.Expr | None = None
        for cond in conds:
            expr = build_condition_expr(lf, cond)
            and_expr = expr if and_expr is None else and_expr & expr
        if and_expr is not None:
            group_exprs.append(and_expr)
    if not group_exprs:
        raise ValueError("All condition groups were empty.")
    final = group_exprs[0]
    for e in group_exprs[1:]:
        final = final | e
    return final
