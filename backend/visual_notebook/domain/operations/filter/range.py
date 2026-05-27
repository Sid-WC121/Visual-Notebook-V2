"""`filter_range` — generic "keep rows where" with operator + range support."""

from __future__ import annotations

import datetime
from typing import Any

import polars as pl

from .._shared import comparison_expr
from ..base import Operation, ParamSpec


def _filter_range(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    # New form (operator-based): full expressivity.
    if "operator" in p:
        compare_to = p.get("compare_to") or "value"
        right_column = (p.get("right_column") or "").strip()
        if compare_to != "column":
            right_column = ""
        operator = p["operator"]
        # Defensive: if comparing to a literal, the user must actually
        # supply one. An empty / None `value` would otherwise become
        # `pl.lit(None)` and silently drop all rows (Polars 3-valued
        # logic: `col > NULL` is always NULL → filtered out).
        if not right_column:
            value = p.get("value")
            if value is None or (isinstance(value, str) and value.strip() == ""):
                raise ValueError("Pick a value to compare against.")
            if operator == "between":
                max_value = p.get("max_value")
                if max_value is None or (isinstance(max_value, str) and max_value.strip() == ""):
                    raise ValueError("Pick an upper bound for the 'between' filter.")
        expr = comparison_expr(
            lf,
            p["column"],
            operator,
            p.get("value"),
            right_column=right_column or None,
            max_value=p.get("max_value"),
        )
        return lf.filter(expr)

    # Legacy form (min/max only) — kept for backward-compat with old
    # persisted notebooks. Auto-swaps if min > max.
    col = p["column"]
    min_val: Any = p["min"]
    max_val: Any = p["max"]

    dtype = lf.collect_schema().get(col)
    if dtype is not None and dtype.is_temporal() and isinstance(min_val, str):
        for parse in (datetime.date.fromisoformat, datetime.datetime.fromisoformat):
            try:
                min_val = parse(min_val)
                max_val = parse(max_val)
                break
            except (ValueError, TypeError):
                continue

    try:
        if min_val is not None and max_val is not None and min_val > max_val:
            min_val, max_val = max_val, min_val
    except TypeError:
        pass

    return lf.filter((pl.col(col) >= min_val) & (pl.col(col) <= max_val))


def _describe(p: dict) -> str:
    if "operator" not in p:
        return f"{p['column']} ∈ [{p['min']}, {p['max']}]"
    op_text = p.get("operator")
    if op_text == "between":
        return f"Keep {p['column']} between {p.get('value')} and {p.get('max_value')}"
    other = (
        p.get("right_column")
        if p.get("compare_to") == "column"
        else p.get("value")
    )
    return f"Keep {p['column']} {op_text} {other}"


OPS: list[Operation] = [
    Operation(
        "filter_range", "Keep rows where", "Filter", "data",
        [
            ParamSpec("column", "column", "Field"),
            ParamSpec(
                "operator", "enum", "Condition",
                options=["between", "=", "!=", ">", ">=", "<", "<="],
                default="between",
            ),
            ParamSpec(
                "compare_to", "enum", "Compare to",
                options=["value", "column"], default="value",
            ),
            ParamSpec("value", "text_optional", "Value / lower value"),
            ParamSpec("max_value", "text_optional", "Upper value (between only)"),
            ParamSpec("right_column", "column_optional", "Other field (optional)"),
        ],
        _filter_range,
        describe=_describe,
    ),
]
