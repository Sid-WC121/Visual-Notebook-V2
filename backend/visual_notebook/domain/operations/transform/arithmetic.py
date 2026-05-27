"""Unified arithmetic / concat (Arithmetic macro-category).

`create_column` produces a single new column from ≥ 2 inputs and an
operator. Arithmetic operators (+, -, *, /, %) require all numeric
inputs; `concat` casts everything to Utf8 and joins with an optional
separator.
"""

from __future__ import annotations

import polars as pl

from .._shared import new_column_name, require_column
from ..base import Operation, ParamSpec


def _create_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    out = new_column_name(schema, p, "new_field")
    inputs = p.get("inputs") or []
    if len(inputs) < 2:
        raise ValueError("Create column needs at least two source fields.")
    for c in inputs:
        require_column(schema, c)
    op = (p.get("operator") or "+").strip()

    if op == "concat":
        sep = p.get("separator")
        sep = "" if sep is None else str(sep)
        parts: list[pl.Expr] = []
        for i, c in enumerate(inputs):
            if i > 0 and sep:
                parts.append(pl.lit(sep))
            parts.append(pl.col(c).cast(pl.Utf8))
        expr = pl.concat_str(parts, ignore_nulls=False)
        return lf.with_columns(expr.alias(out))

    # Arithmetic — require numeric inputs.
    for c in inputs:
        if not schema[c].is_numeric():
            raise ValueError(f"Field {c!r} is not numeric — required for {op}.")
    expr: pl.Expr = pl.col(inputs[0])
    for c in inputs[1:]:
        right = pl.col(c)
        if op == "+":
            expr = expr + right
        elif op == "-":
            expr = expr - right
        elif op == "*":
            expr = expr * right
        elif op == "/":
            expr = expr / right
        elif op == "%":
            expr = expr % right
        else:
            raise ValueError(f"Unknown operator: {op!r}")
    return lf.with_columns(expr.alias(out))


def _describe(p: dict) -> str:
    cols = p.get("inputs") or []
    opx = p.get("operator", "+")
    sep = f" {opx} ".replace(" concat ", " ‖ ")
    head = sep.join(cols[:4])
    tail = " …" if len(cols) > 4 else ""
    return f"Create {p['new_name']} = {head}{tail}"


OPS: list[Operation] = [
    Operation(
        "create_column", "Create column (math / concat)", "Arithmetic", "data",
        [
            ParamSpec("new_name", "text", "New field name"),
            ParamSpec("inputs", "columns_multi", "Source fields (≥ 2)"),
            ParamSpec(
                "operator", "enum", "Operation",
                options=["+", "-", "*", "/", "%", "concat"], default="+",
            ),
            ParamSpec("separator", "text_optional", "Separator (concat only)"),
        ],
        _create_column,
        describe=_describe,
    ),
]
