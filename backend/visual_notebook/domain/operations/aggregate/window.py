"""Window-style ops: rolling, % of total, rank."""

from __future__ import annotations

import polars as pl

from .._shared import new_column_name, require_column
from ..base import Operation, ParamSpec


def _rolling_window(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Rolling window needs a numeric column.")
    agg = (p.get("agg") or "mean").strip()
    try:
        window = int(p["window_size"])
    except (TypeError, ValueError, KeyError):
        raise ValueError("Pick a positive window size.")
    if window < 2:
        raise ValueError("Window size must be at least 2.")
    sort_by = (p.get("sort_by") or "").strip() or None
    out = new_column_name(schema, p, f"{col}_rolling_{agg}_{window}")
    base = pl.col(col)
    if agg == "mean":
        expr = base.rolling_mean(window_size=window, min_samples=1)
    elif agg == "sum":
        expr = base.rolling_sum(window_size=window, min_samples=1)
    elif agg == "std":
        expr = base.rolling_std(window_size=window, min_samples=1)
    elif agg == "min":
        expr = base.rolling_min(window_size=window, min_samples=1)
    elif agg == "max":
        expr = base.rolling_max(window_size=window, min_samples=1)
    else:
        raise ValueError(f"Unknown rolling agg: {agg!r}")
    if sort_by:
        require_column(schema, sort_by, "Sort field")
        lf = lf.sort(sort_by)
    return lf.with_columns(expr.alias(out))


def _pct_of_total(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Need a numeric column.")
    partition = p.get("partition_by") or []
    if isinstance(partition, str):
        partition = [partition] if partition else []
    for c in partition:
        require_column(schema, c, "Partition field")
    out = new_column_name(schema, p, f"{col}_pct")
    if partition:
        denom = pl.col(col).sum().over(partition)
    else:
        denom = pl.col(col).sum()
    return lf.with_columns((pl.col(col) / denom * 100).alias(out))


def _rank(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    method = (p.get("method") or "dense").strip()
    descending = (p.get("order") or "asc") == "desc"
    partition = p.get("partition_by") or []
    if isinstance(partition, str):
        partition = [partition] if partition else []
    for c in partition:
        require_column(schema, c, "Partition field")
    out = new_column_name(schema, p, f"{col}_rank")
    rank_expr = pl.col(col).rank(method=method, descending=descending)
    if partition:
        rank_expr = pl.col(col).rank(method=method, descending=descending).over(partition)
    return lf.with_columns(rank_expr.alias(out))


def _describe_pct(p: dict) -> str:
    part = p.get("partition_by") or []
    if isinstance(part, str):
        part = [part] if part else []
    part_txt = f" over [{', '.join(part[:3])}]" if part else ""
    return f"% of total of {p.get('column', '?')}{part_txt}"


def _describe_rank(p: dict) -> str:
    part = p.get("partition_by") or []
    if isinstance(part, str):
        part = [part] if part else []
    part_txt = f" within [{', '.join(part[:3])}]" if part else ""
    return (
        f"Rank {p.get('column', '?')} "
        f"({p.get('method', 'dense')}, {p.get('order', 'asc')}){part_txt}"
    )


def _lag_lead(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    out = new_column_name(schema, p, f"{col}_{p.get('direction', 'lag')}")
    n = int(p.get("n", 1))
    direction = p.get("direction", "lag")
    by = p.get("by") or ""
    expr = pl.col(col).shift(n) if direction == "lag" else pl.col(col).shift(-n)
    if by:
        require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _cumulative(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Cumulative needs a numeric column.")
    agg = (p.get("agg") or "sum").strip().lower()
    out = new_column_name(schema, p, f"{col}_cum_{agg}")
    c = pl.col(col)
    if agg == "sum":
        expr = c.cum_sum()
    elif agg == "mean":
        expr = c.cum_sum() / pl.int_range(1, pl.count() + 1)
    elif agg == "min":
        expr = c.cum_min()
    elif agg == "max":
        expr = c.cum_max()
    else:
        raise ValueError(f"Unknown cumulative function: {agg!r}")
    by = p.get("by") or ""
    if by:
        require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _pct_change(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Pct change needs a numeric column.")
    out = new_column_name(schema, p, f"{col}_pct_change")
    n = int(p.get("n", 1))
    by = p.get("by") or ""
    expr = (pl.col(col) / pl.col(col).shift(n) - 1) * 100
    if by:
        require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _normalize(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Normalize needs a numeric column.")
    out = new_column_name(schema, p, f"{col}_norm")
    method = (p.get("method") or "min_max").strip().lower()
    by = p.get("by") or ""
    c = pl.col(col)
    if method == "min_max":
        expr = (c - c.min()) / (c.max() - c.min()).replace({0: None})
    elif method == "z_score":
        expr = (c - c.mean()) / c.std().replace({0: None})
    else:
        raise ValueError(f"Unknown normalize method: {method!r}")
    if by:
        require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


OPS: list[Operation] = [
    Operation(
        "rolling_window", "Rolling window", "Window", "data",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("window_size", "int", "Window size (rows)", default=7),
            ParamSpec(
                "agg", "enum", "Aggregation",
                options=["mean", "sum", "std", "min", "max"], default="mean",
            ),
            ParamSpec("sort_by", "column_optional", "Sort by (optional)"),
            ParamSpec("new_name", "text_optional", "New field name (optional)"),
        ],
        _rolling_window,
        describe=lambda p: (
            f"Rolling {p.get('agg', 'mean')}({p.get('column', '?')}, "
            f"window={p.get('window_size', '?')})"
        ),
    ),
    Operation(
        "pct_of_total", "% of total", "Window", "data",
        [
            ParamSpec("column", "column_numeric", "Value column"),
            ParamSpec(
                "partition_by", "columns_multi",
                "Partition by (optional — leave empty for global %)",
            ),
            ParamSpec("new_name", "text_optional", "New field name (optional)"),
        ],
        _pct_of_total,
        describe=_describe_pct,
    ),
    Operation(
        "rank", "Rank", "Window", "data",
        [
            ParamSpec("column", "column", "Column to rank"),
            ParamSpec(
                "method", "enum", "Method",
                options=["dense", "ordinal", "min", "max", "average"], default="dense",
            ),
            ParamSpec("order", "enum", "Order", options=["asc", "desc"], default="asc"),
            ParamSpec("partition_by", "columns_multi", "Partition by (optional)"),
            ParamSpec("new_name", "text_optional", "New field name (optional)"),
        ],
        _rank,
        describe=_describe_rank,
    ),
    Operation(
        "lag_lead", "Shift rows (lag / lead)", "Window", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec("direction", "enum", "Direction", options=["lag", "lead"], default="lag"),
            ParamSpec("n", "int", "Steps", default=1),
            ParamSpec("by", "column_optional", "Partition by (optional)"),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _lag_lead,
        describe=lambda p: f"{p.get('direction', 'lag')}({p['column']}, {p.get('n', 1)}) → {p['new_name']}",
    ),
    Operation(
        "cumulative", "Cumulative total", "Window", "data",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("agg", "enum", "Function", options=["sum", "mean", "min", "max"], default="sum"),
            ParamSpec("by", "column_optional", "Partition by (optional)"),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _cumulative,
        describe=lambda p: f"Cum{p.get('agg', 'sum')}({p['column']}) → {p['new_name']}",
    ),
    Operation(
        "pct_change", "% change", "Window", "data",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("n", "int", "Periods", default=1),
            ParamSpec("by", "column_optional", "Partition by (optional)"),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _pct_change,
        describe=lambda p: f"Δ%({p['column']}) → {p['new_name']}",
    ),
    Operation(
        "normalize", "Normalize values", "Window", "data",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("method", "enum", "Method", options=["min_max", "z_score"], default="min_max"),
            ParamSpec("by", "column_optional", "Partition by (optional)"),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _normalize,
        describe=lambda p: f"Normalize {p['column']} ({p.get('method', 'min_max')}) → {p['new_name']}",
    ),
]
