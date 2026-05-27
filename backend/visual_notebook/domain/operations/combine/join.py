"""Multi-dataset combine ops: inner/left/outer/anti joins + union.

The session-side Controller passes itself in as `params['__controller__']`
so these ops can pull the secondary LazyFrame from the session's
`secondary` registry. That key is stripped before any value reaches the
client.
"""

from __future__ import annotations

import polars as pl

from ..base import Operation, ParamSpec


# ---------- Internal helpers ----------


def _resolve_secondary_lf(p: dict) -> tuple[pl.LazyFrame, str]:
    """Pull the secondary LazyFrame out of the injected controller."""
    ctrl = p.get("__controller__")
    name = p.get("secondary_dataset")
    if ctrl is None:
        raise ValueError("Internal error: controller not injected for join op.")
    if not name:
        raise ValueError("Pick a secondary dataset to join with.")
    ds = ctrl.get_secondary(name)
    return ds.lf, name


def _resolve_keys(
    primary_schema: pl.Schema,
    secondary_schema: pl.Schema,
    p: dict,
) -> tuple[str, str]:
    left_on = (p.get("left_on") or "").strip()
    right_on = (p.get("right_on") or "").strip()
    if not left_on:
        raise ValueError("Pick a primary key column.")
    if not right_on:
        raise ValueError("Pick a secondary key column.")
    if left_on not in primary_schema:
        raise ValueError(f"Primary key not found: {left_on!r}")
    if right_on not in secondary_schema:
        raise ValueError(f"Secondary key not found: {right_on!r}")
    return left_on, right_on


def _cast_join_keys(
    lf: pl.LazyFrame, right_lf: pl.LazyFrame, left_on: str, right_on: str
) -> tuple[pl.LazyFrame, pl.LazyFrame]:
    """Cast both keys to Utf8 if their dtypes differ — robust to silent mismatches."""
    p_dtype = lf.collect_schema()[left_on]
    s_dtype = right_lf.collect_schema()[right_on]
    if str(p_dtype) != str(s_dtype):
        lf = lf.with_columns(pl.col(left_on).cast(pl.Utf8))
        right_lf = right_lf.with_columns(pl.col(right_on).cast(pl.Utf8))
    return lf, right_lf


def _do_join(lf: pl.LazyFrame, p: dict, how: str) -> pl.LazyFrame:
    right_lf, ds_name = _resolve_secondary_lf(p)
    left_on, right_on = _resolve_keys(lf.collect_schema(), right_lf.collect_schema(), p)
    lf, right_lf = _cast_join_keys(lf, right_lf, left_on, right_on)
    suffix = f" ({ds_name})"
    return lf.join(right_lf, left_on=left_on, right_on=right_on, how=how, suffix=suffix)


# ---------- Op handlers ----------


def _join_inner(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="inner")


def _join_left(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="left")


def _join_outer(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="full")


def _join_anti(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    right_lf, _name = _resolve_secondary_lf(p)
    left_on, right_on = _resolve_keys(lf.collect_schema(), right_lf.collect_schema(), p)
    lf, right_lf = _cast_join_keys(lf, right_lf, left_on, right_on)
    return lf.join(right_lf, left_on=left_on, right_on=right_on, how="anti")


def _union_rows(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Concat vertically. `diagonal_relaxed` tolerates missing columns on
    either side (they become null), matching Tableau's union UX."""
    right_lf, _name = _resolve_secondary_lf(p)
    return pl.concat([lf, right_lf], how="diagonal_relaxed")


# ---------- Registry ----------


def _keys_block() -> list[ParamSpec]:
    """Shared param block for inner/left/outer/anti joins."""
    return [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
        ParamSpec("left_on", "column", "Primary key"),
        ParamSpec(
            "right_on", "secondary_column", "Secondary key",
            depends_on="secondary_dataset",
        ),
    ]


def _describe_join(label: str):
    def _inner(p: dict) -> str:
        return (
            f"{label} join "
            f"{p.get('secondary_dataset', '?')} on "
            f"{p.get('left_on', '?')} = {p.get('right_on', '?')}"
        )
    return _inner


OPS: list[Operation] = [
    Operation(
        "join_inner", "Inner join", "Join", "data",
        _keys_block(),
        _join_inner,
        describe=_describe_join("Inner"),
    ),
    Operation(
        "join_left", "Left join", "Join", "data",
        _keys_block(),
        _join_left,
        describe=_describe_join("Left"),
    ),
    Operation(
        "join_outer", "Outer (full) join", "Join", "data",
        _keys_block(),
        _join_outer,
        describe=_describe_join("Outer"),
    ),
    Operation(
        "join_anti", "Anti join (rows NOT in secondary)", "Join", "data",
        _keys_block(),
        _join_anti,
        describe=lambda p: (
            f"Anti join with {p.get('secondary_dataset', '?')} on "
            f"{p.get('left_on', '?')} = {p.get('right_on', '?')}"
        ),
    ),
    Operation(
        "union_rows", "Union (concat rows)", "Join", "data",
        [ParamSpec("secondary_dataset", "secondary_dataset", "With dataset")],
        _union_rows,
        describe=lambda p: f"Union with {p.get('secondary_dataset', '?')}",
    ),
]
