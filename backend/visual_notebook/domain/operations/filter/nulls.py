"""Null-related filters.

`filter_not_null` / `filter_null` are 1-column shortcuts.
`drop_rows_any_null` / `keep_rows_any_null` work on any subset of columns
(empty subset means "all columns").
"""

from __future__ import annotations

import polars as pl

from ..base import Operation, ParamSpec


def _filter_not_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).is_not_null())


def _filter_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).is_null())


def _drop_rows_any_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    cols = p.get("columns") or []
    if not cols:
        return lf.drop_nulls()
    schema = lf.collect_schema()
    missing = [c for c in cols if c not in schema]
    if missing:
        raise ValueError(f"Column(s) not found: {', '.join(missing)}")
    return lf.drop_nulls(subset=cols)


def _keep_rows_any_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    cols = p.get("columns") or []
    schema = lf.collect_schema()
    if not cols:
        cols = list(schema)
    missing = [c for c in cols if c not in schema]
    if missing:
        raise ValueError(f"Column(s) not found: {', '.join(missing)}")
    if not cols:
        return lf
    return lf.filter(pl.any_horizontal([pl.col(c).is_null() for c in cols]))


def _describe_drop_keep(verb: str):
    def _inner(p: dict) -> str:
        cols = p.get("columns") or []
        if not cols:
            return f"{verb} rows with any null"
        sample = ", ".join(cols[:3])
        more = ", …" if len(cols) > 3 else ""
        prefix = "Drop incomplete" if verb == "Drop" else "Keep rows with any null in"
        return f"{prefix} {{{sample}{more}}}" if verb == "Drop" else f"{prefix} {{{sample}{more}}}"
    return _inner


OPS: list[Operation] = [
    Operation(
        "filter_not_null", "Drop nulls in column", "Filter", "data",
        [ParamSpec("column", "column", "Column")],
        _filter_not_null,
        describe=lambda p: f"{p['column']} not null",
    ),
    Operation(
        "filter_null", "Keep only nulls", "Filter", "data",
        [ParamSpec("column", "column", "Column")],
        _filter_null,
        describe=lambda p: f"{p['column']} is null",
    ),
    Operation(
        "drop_rows_any_null", "Drop rows with any null", "Filter", "data",
        [
            ParamSpec(
                "columns", "columns_multi",
                "Restrict to columns (optional — leave empty for all)",
            )
        ],
        _drop_rows_any_null,
        describe=_describe_drop_keep("Drop"),
    ),
    Operation(
        "keep_rows_any_null", "Keep rows with any null", "Filter", "data",
        [
            ParamSpec(
                "columns", "columns_multi",
                "Restrict to columns (optional — leave empty for all)",
            )
        ],
        _keep_rows_any_null,
        describe=_describe_drop_keep("Keep"),
    ),
]
