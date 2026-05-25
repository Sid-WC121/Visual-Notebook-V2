"""`group_by` — supports both single-agg (legacy) and multi-agg modes.

The frontend `multi_agg` ParamSpec carries a list of `{column, agg}`
pairs that becomes the preferred mode here. The legacy single
`target` + `agg` shape is still accepted so old persisted notebooks
keep replaying.
"""

from __future__ import annotations

import polars as pl

from ..base import Operation, ParamSpec


def _group_by(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    by_raw = p["by"]
    # Backward-compat: accept either a single column name (str) or a list.
    if isinstance(by_raw, str):
        by_cols = [by_raw] if by_raw else []
    else:
        by_cols = list(by_raw or [])
    schema = lf.collect_schema()

    if not by_cols:
        raise ValueError("Pick at least one column to group by.")
    missing = [c for c in by_cols if c not in schema]
    if missing:
        raise ValueError(f"Group-by column(s) not found: {', '.join(missing)}")

    # ---- multi-agg mode (preferred when `aggregations` is provided) ----
    aggregations = p.get("aggregations") or []
    if aggregations:
        agg_exprs: list[pl.Expr] = []
        for spec in aggregations:
            agg_name = (spec.get("agg") or "").strip()
            tgt = (spec.get("column") or "").strip()
            if agg_name == "count":
                # `column` is decorative — count is row-count of the group.
                alias = tgt or "count"
                agg_exprs.append(pl.len().alias(f"{alias}_count" if tgt else "count"))
                continue
            if not tgt:
                raise ValueError(f"Aggregation '{agg_name}' needs a column.")
            if tgt not in schema:
                raise ValueError(f"Aggregation target not found: {tgt!r}")
            tgt_expr = pl.col(tgt)
            if agg_name in ("sum", "mean") and not schema[tgt].is_numeric():
                raise ValueError(
                    f"Aggregation '{agg_name}' on {tgt!r} requires a numeric column "
                    f"(got {schema[tgt]})."
                )
            agg_map = {
                "sum": tgt_expr.sum(),
                "mean": tgt_expr.mean(),
                "min": tgt_expr.min(),
                "max": tgt_expr.max(),
            }
            if agg_name not in agg_map:
                raise ValueError(f"Unknown aggregation: {agg_name!r}")
            agg_exprs.append(agg_map[agg_name].alias(f"{tgt}_{agg_name}"))
        return lf.group_by(by_cols).agg(agg_exprs).sort(by_cols)

    # ---- legacy single-agg mode ----
    target = (p.get("target") or "").strip() or None
    agg = p["agg"]

    if agg == "count":
        return lf.group_by(by_cols).agg(pl.len().alias("count")).sort(by_cols)

    if not target:
        raise ValueError(f"Aggregation '{agg}' requires a target column.")
    if target not in schema:
        raise ValueError(f"Target column not found: {target!r}")
    target_dtype = schema[target]
    if agg in ("sum", "mean") and not target_dtype.is_numeric():
        raise ValueError(
            f"Aggregation '{agg}' requires a numeric target column "
            f"(got {target_dtype})."
        )

    expr = pl.col(target)
    agg_map = {
        "sum": expr.sum(),
        "mean": expr.mean(),
        "min": expr.min(),
        "max": expr.max(),
    }
    if agg not in agg_map:
        raise ValueError(f"Unknown aggregation: {agg!r}")
    return (
        lf.group_by(by_cols)
          .agg(agg_map[agg].alias(f"{target}_{agg}"))
          .sort(by_cols)
    )


def _describe(p: dict) -> str:
    by_raw = p.get("by")
    by_list = [by_raw] if isinstance(by_raw, str) else list(by_raw or [])
    by_txt = ", ".join(by_list[:3]) + (" …" if len(by_list) > 3 else "")
    aggs = p.get("aggregations") or []
    if aggs:
        parts = []
        for a in aggs[:3]:
            col = a.get("column") or "*"
            parts.append(f"{a.get('agg', '?')}({col})")
        tail = " …" if len(aggs) > 3 else ""
        return f"Group by {by_txt} → {', '.join(parts)}{tail}"
    return f"Group by {by_txt} → {p.get('agg', '?')}({p.get('target') or '*'})"


OPS: list[Operation] = [
    Operation(
        "group_by", "Group by + aggregate", "Group", "data",
        [
            ParamSpec("by", "columns_multi", "Group by (one or more)"),
            ParamSpec("aggregations", "multi_agg", "Aggregations (column + function pairs)"),
            # Legacy single-agg fields kept for backward-compat with persisted notebooks.
            # The frontend hides them when `aggregations` is non-empty.
            ParamSpec("target", "column_optional", "(legacy) Single target column"),
            ParamSpec(
                "agg", "enum", "(legacy) Single aggregation",
                options=["count", "sum", "mean", "min", "max"], default="count",
            ),
        ],
        _group_by,
        describe=_describe,
    ),
]
