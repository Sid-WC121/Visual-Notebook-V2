"""Single-branch CASE WHEN (Derive macro-category).

For multi-branch case statements you'd register a sibling op here. The
single-branch flavour stays minimal: one condition, a then-value, an
else-value.
"""

from __future__ import annotations

import polars as pl

from .._shared import comparison_expr, new_column_name, parse_loose_literal
from ..base import Operation, ParamSpec


def _derive_conditional_value(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    out = new_column_name(schema, p, "conditional_value")
    compare_to = p.get("compare_to") or "value"
    right_column = (p.get("right_column") or "").strip()
    if compare_to != "column":
        right_column = ""
    condition = comparison_expr(
        lf,
        p["if_column"],
        p["operator"],
        p.get("if_value"),
        right_column=right_column or None,
    )
    then_value = parse_loose_literal(p.get("then_value"))
    else_value = parse_loose_literal(p.get("else_value"))
    return lf.with_columns(
        pl.when(condition)
        .then(pl.lit(then_value))
        .otherwise(pl.lit(else_value))
        .alias(out)
    )


OPS: list[Operation] = [
    Operation(
        "derive_conditional_value", "Create conditional value", "Derive", "data",
        [
            ParamSpec("new_name", "text", "New field name"),
            ParamSpec("if_column", "column", "If field"),
            ParamSpec(
                "operator", "enum", "Condition",
                options=["=", "!=", ">", ">=", "<", "<="], default="=",
            ),
            ParamSpec(
                "compare_to", "enum", "Compare to",
                options=["value", "column"], default="value",
            ),
            ParamSpec("if_value", "text_optional", "Value"),
            ParamSpec("right_column", "column_optional", "Other field (optional)"),
            ParamSpec("then_value", "text", "Then value"),
            ParamSpec("else_value", "text", "Otherwise value"),
        ],
        _derive_conditional_value,
        describe=lambda p: f"Create {p['new_name']} from condition",
    ),
]
