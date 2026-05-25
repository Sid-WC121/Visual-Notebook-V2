"""Simple equality + substring filters."""

from __future__ import annotations

import polars as pl

from ..base import Operation, ParamSpec


def _filter_equals(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).cast(pl.Utf8) == str(p["value"]))


def _filter_in_values(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    values = p["values"] or []
    if not values:
        return lf
    return lf.filter(pl.col(p["column"]).cast(pl.Utf8).is_in([str(v) for v in values]))


def _filter_text_contains(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    text = p.get("text") or ""
    if not text:
        return lf
    return lf.filter(pl.col(p["column"]).cast(pl.Utf8).str.contains(text, literal=True))


def _describe_in_values(p: dict) -> str:
    vals = p.get("values") or []
    sample = ", ".join(str(v) for v in vals[:3])
    more = f" +{len(vals) - 3}" if len(vals) > 3 else ""
    return f"{p['column']} ∈ {{{sample}{more}}}"


OPS: list[Operation] = [
    Operation(
        "filter_equals", "Filter by value (equals)", "Filter", "data",
        [
            ParamSpec("column", "column_categorical", "Column"),
            ParamSpec("value", "value_from_column", "Value", depends_on="column"),
        ],
        _filter_equals,
        describe=lambda p: f"{p['column']} = {p['value']!r}",
    ),
    Operation(
        "filter_in_values", "Filter by multiple values (in)", "Filter", "data",
        [
            ParamSpec("column", "column_categorical", "Column"),
            ParamSpec("values", "multi_values_from_column", "Values", depends_on="column"),
        ],
        _filter_in_values,
        describe=_describe_in_values,
    ),
    Operation(
        "filter_text_contains", "Filter by text contains", "Filter", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec("text", "text", "Substring"),
        ],
        _filter_text_contains,
        describe=lambda p: f"{p['column']} contains {p['text']!r}",
    ),
]
