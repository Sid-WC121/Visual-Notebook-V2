"""Composite AND/OR filter — `(c1 AND c2) OR (c3 AND c4) OR …`."""

from __future__ import annotations

import polars as pl

from .._shared import build_groups_expr
from ..base import Operation, ParamSpec


def _filter_composite(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    groups = p.get("groups") or []
    if not groups:
        raise ValueError("Add at least one condition group.")
    return lf.filter(build_groups_expr(lf, groups))


def _describe(p: dict) -> str:
    n = len(p.get("groups") or [])
    return f"Composite filter ({n} group{'s' if n != 1 else ''})"


OPS: list[Operation] = [
    Operation(
        "filter_composite", "Composite filter (AND / OR groups)", "Filter", "data",
        [
            ParamSpec(
                "groups", "condition_groups",
                "Groups (AND within a group · OR between groups)",
            )
        ],
        _filter_composite,
        describe=_describe,
    ),
]
