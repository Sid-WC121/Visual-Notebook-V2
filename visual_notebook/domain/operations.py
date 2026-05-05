"""Operation registry — the data-driven core of the system.

Each `Operation` declares its identity, the menu it lives under, its
parameters (as `ParamSpec`), and an `apply` callable. The UI auto-builds
menu items and dialogs from this list — adding a new operation is a
single registry entry.

Op kinds:
  - "data" → `apply(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame`
  - "viz"  → `apply(df: pl.DataFrame, params: dict) -> bokeh Figure | str`
  - "view" → `apply(lf: pl.LazyFrame, params: dict) -> bokeh Figure | str`
            (read-only inspection; does not advance history)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

import polars as pl

from visual_notebook.viz.bar_topn import bar_topn
from visual_notebook.viz.heatmap import heatmap
from visual_notebook.viz.histogram import histogram
from visual_notebook.viz.map_folium import map_folium
from visual_notebook.viz.scatter import scatter
from visual_notebook.viz.timeline import timeline


@dataclass(frozen=True)
class ParamSpec:
    """Declarative spec for one operation parameter.

    `kind` drives widget selection in the dialog builder. Recognised
    values: "column", "column_numeric", "column_categorical",
    "column_temporal", "int", "number", "enum", "text".
    """

    name: str
    kind: str
    label: str
    options: list | None = None
    default: Any = None


@dataclass(frozen=True)
class Operation:
    id: str
    label: str
    menu: str  # "Data" | "Filter" | "Group" | "Visualize" | "View"
    kind: str  # "data" | "viz" | "view"
    params: list[ParamSpec]
    apply: Callable[..., Any]


# ── data operations ─────────────────────────────────────────────────────

def _sort_by(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.sort(params["column"], descending=(params["order"] == "desc"))


def _keep_top_n(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.head(int(params["n"]))


def _drop_column(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.drop(params["column"])


def _rename_column(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.rename({params["column"]: params["new_name"]})


# ── filter operations ───────────────────────────────────────────────────

def _filter_range(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    col = params["column"]
    return lf.filter(
        (pl.col(col) >= params["min"]) & (pl.col(col) <= params["max"])
    )


def _filter_text_contains(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.filter(
        pl.col(params["column"]).cast(pl.Utf8).str.contains(params["text"])
    )


def _filter_equals(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(params["column"]).cast(pl.Utf8) == str(params["value"]))


def _filter_in_values(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    values = params["values"] or []
    if not values:
        # Nothing selected → no-op rather than empty result, more useful UX.
        return lf
    return lf.filter(pl.col(params["column"]).cast(pl.Utf8).is_in([str(v) for v in values]))


def _filter_not_null(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(params["column"]).is_not_null())


def _filter_null(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(params["column"]).is_null())


# ── group operations ────────────────────────────────────────────────────

def _group_by(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame:
    by = params["by"]
    target = params["target"]
    agg = params["agg"]
    expr = pl.col(target)
    if agg == "count":
        agg_expr = pl.len().alias(f"{target}_count")
    elif agg == "sum":
        agg_expr = expr.sum().alias(f"{target}_sum")
    elif agg == "mean":
        agg_expr = expr.mean().alias(f"{target}_mean")
    elif agg == "min":
        agg_expr = expr.min().alias(f"{target}_min")
    elif agg == "max":
        agg_expr = expr.max().alias(f"{target}_max")
    else:
        raise ValueError(f"Unknown aggregation: {agg!r}")
    return lf.group_by(by).agg(agg_expr).sort(by)


# ── view operations (read-only) ─────────────────────────────────────────

# Map polars dtype string → (kind tag, badge label) used for the schema
# pills. Falls back to "other" for nested types and the like.
_TYPE_KIND = {
    "Float32": ("numeric", "f32"),  "Float64": ("numeric", "f64"),
    "Int8":    ("numeric", "i8"),   "Int16":   ("numeric", "i16"),
    "Int32":   ("numeric", "i32"),  "Int64":   ("numeric", "i64"),
    "UInt8":   ("numeric", "u8"),   "UInt16":  ("numeric", "u16"),
    "UInt32":  ("numeric", "u32"),  "UInt64":  ("numeric", "u64"),
    "Utf8":    ("categorical", "str"), "String": ("categorical", "str"),
    "Categorical": ("categorical", "cat"),
    "Date":    ("temporal", "date"),
    "Datetime": ("temporal", "ts"),
    "Time":    ("temporal", "time"),
    "Boolean": ("boolean", "bool"),
}


def _classify_dtype(dtype) -> tuple[str, str]:
    name = str(dtype).split("(", 1)[0]
    return _TYPE_KIND.get(name, ("other", "?"))


def _view_schema(lf: pl.LazyFrame, params: dict) -> str:
    schema = lf.collect_schema()
    n = len(schema)

    # Single-collect aggregate of null counts (always) + min/max for
    # numeric/temporal. Cheap on tabular data; one full scan total.
    null_exprs = [pl.col(c).null_count().alias(f"__nulls__{c}") for c in schema]
    range_cols: list[str] = []
    range_exprs = []
    for c, dt in schema.items():
        kind, _ = _classify_dtype(dt)
        if kind in ("numeric", "temporal"):
            range_cols.append(c)
            range_exprs.append(pl.col(c).min().alias(f"__min__{c}"))
            range_exprs.append(pl.col(c).max().alias(f"__max__{c}"))
    try:
        stats_row = lf.select(*null_exprs, *range_exprs).collect().row(0, named=True)
    except Exception:  # noqa: BLE001 — schema view should never error out
        stats_row = {}

    type_counts = {"numeric": 0, "categorical": 0, "temporal": 0, "boolean": 0, "other": 0}

    cards_html = []
    for col_name, dtype in schema.items():
        kind, _ = _classify_dtype(dtype)
        type_counts[kind] = type_counts.get(kind, 0) + 1

        nulls = int(stats_row.get(f"__nulls__{col_name}", 0) or 0)
        meta_chips: list[str] = []
        if kind in ("numeric", "temporal"):
            mn = stats_row.get(f"__min__{col_name}")
            mx = stats_row.get(f"__max__{col_name}")
            if mn is not None and mx is not None:
                meta_chips.append(f"<span>{_short(mn)} → {_short(mx)}</span>")
        if nulls:
            meta_chips.append(
                f'<span class="vn-sch-null">{nulls:,} null{"s" if nulls != 1 else ""}</span>'
            )
        else:
            meta_chips.append('<span class="vn-sch-clean">complete</span>')

        cards_html.append(
            f'<div class="vn-sch-card vn-sch-card-{kind}">'
            f'  <div class="vn-sch-card-row">'
            f'    <span class="vn-sch-name">{col_name}</span>'
            f'    <span class="vn-sch-type">{dtype}</span>'
            f'  </div>'
            f'  <div class="vn-sch-card-meta">{" ".join(meta_chips)}</div>'
            f'</div>'
        )

    # Type breakdown chips at the top
    summary_chips = []
    for kind, label in [
        ("numeric", "numeric"),
        ("categorical", "categorical"),
        ("temporal", "temporal"),
        ("boolean", "boolean"),
        ("other", "other"),
    ]:
        if type_counts.get(kind):
            summary_chips.append(
                f'<span class="vn-sch-tag vn-sch-tag-{kind}">'
                f'<i></i>{type_counts[kind]} {label}'
                f'</span>'
            )

    return f"""
<style>
.vn-sch-wrap {{
  padding: 18px 16px 22px 16px;
  font-family: -apple-system, system-ui, sans-serif;
}}
.vn-sch-head {{
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap;
  margin-bottom: 14px;
}}
.vn-sch-title {{
  font-size: 16px; font-weight: 600; color: #e8e8ee;
  display: flex; align-items: center; gap: 10px;
}}
.vn-sch-title::before {{
  content: ""; width: 8px; height: 8px; border-radius: 2px;
  background: linear-gradient(135deg, #6366f1, #818cf8);
  box-shadow: 0 0 10px rgba(99,102,241,0.5);
}}
.vn-sch-title small {{
  font-weight: 400; color: #6a6a78; font-size: 12px;
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
}}
.vn-sch-summary {{
  display: flex; gap: 6px; flex-wrap: wrap;
}}
.vn-sch-tag {{
  font-size: 11px;
  padding: 4px 10px;
  border-radius: 999px;
  background: #1c1c22;
  border: 1px solid #2a2a30;
  color: #c8c8d0;
  display: inline-flex; align-items: center; gap: 6px;
}}
.vn-sch-tag i {{
  width: 6px; height: 6px; border-radius: 50%;
}}
.vn-sch-tag-numeric     i {{ background: #6366f1; box-shadow: 0 0 6px #6366f1; }}
.vn-sch-tag-categorical i {{ background: #10b981; box-shadow: 0 0 6px #10b981; }}
.vn-sch-tag-temporal    i {{ background: #f59e0b; box-shadow: 0 0 6px #f59e0b; }}
.vn-sch-tag-boolean     i {{ background: #ec4899; box-shadow: 0 0 6px #ec4899; }}
.vn-sch-tag-other       i {{ background: #6a6a78; }}

.vn-sch-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 8px;
}}
.vn-sch-card {{
  background: #1c1c22;
  border: 1px solid #2a2a30;
  border-left: 3px solid #6a6a78;
  border-radius: 8px;
  padding: 10px 12px;
  transition: all 0.12s ease;
}}
.vn-sch-card:hover {{
  background: #232329;
  border-color: #3a3a44;
  transform: translateY(-1px);
}}
.vn-sch-card-numeric     {{ border-left-color: #6366f1; }}
.vn-sch-card-categorical {{ border-left-color: #10b981; }}
.vn-sch-card-temporal    {{ border-left-color: #f59e0b; }}
.vn-sch-card-boolean     {{ border-left-color: #ec4899; }}
.vn-sch-card-row {{
  display: flex; align-items: center; justify-content: space-between;
  gap: 8px; margin-bottom: 5px;
}}
.vn-sch-name {{
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
  font-size: 13px;
  color: #e8e8ee;
  font-weight: 500;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}}
.vn-sch-type {{
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
  font-size: 10px;
  padding: 2px 7px;
  border-radius: 4px;
  background: rgba(99,102,241,0.10);
  border: 1px solid rgba(99,102,241,0.25);
  color: #a5b4fc;
  white-space: nowrap; flex-shrink: 0;
}}
.vn-sch-card-meta {{
  display: flex; gap: 6px; flex-wrap: wrap;
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
  font-size: 10px;
  color: #9a9aa8;
}}
.vn-sch-card-meta span {{
  padding: 2px 7px;
  background: #14141a;
  border: 1px solid #22222a;
  border-radius: 4px;
}}
.vn-sch-null  {{ color: #f97171 !important; border-color: rgba(239,68,68,0.3) !important; }}
.vn-sch-clean {{ color: #6ee7b7 !important; border-color: rgba(16,185,129,0.25) !important; }}
</style>
<div class="vn-sch-wrap">
  <div class="vn-sch-head">
    <div class="vn-sch-title">Schema <small>{n} column{'' if n == 1 else 's'}</small></div>
    <div class="vn-sch-summary">{"".join(summary_chips)}</div>
  </div>
  <div class="vn-sch-grid">{"".join(cards_html)}</div>
</div>
"""


def _short(v: Any) -> str:
    """Compact representation for stats badges."""
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)


def _view_row_count(lf: pl.LazyFrame, params: dict) -> str:
    n = int(lf.select(pl.len()).collect().item())
    return f"""
<style>
.vn-rc-wrap {{
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 60px 20px;
  font-family: -apple-system, system-ui, sans-serif;
}}
.vn-rc-label {{
  font-size: 11px; text-transform: uppercase; letter-spacing: 1.4px;
  color: #6a6a78; font-weight: 600; margin-bottom: 14px;
}}
.vn-rc-value {{
  font-size: 64px; font-weight: 700; line-height: 1;
  font-family: ui-monospace, "SF Mono", Menlo, monospace;
  background: linear-gradient(180deg, #ffffff 0%, #a5b4fc 100%);
  -webkit-background-clip: text; background-clip: text;
  color: transparent;
  margin-bottom: 12px;
}}
.vn-rc-sub {{
  font-size: 13px; color: #9a9aa8;
}}
</style>
<div class="vn-rc-wrap">
  <div class="vn-rc-label">Current state</div>
  <div class="vn-rc-value">{n:,}</div>
  <div class="vn-rc-sub">{'row' if n == 1 else 'rows'} after current operation chain</div>
</div>
"""


# ── registry ────────────────────────────────────────────────────────────

OPERATIONS: list[Operation] = [
    # Data ────────────────────────────────────────────────
    Operation(
        id="sort_by",
        label="Sort by column",
        menu="Data",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column", label="Column"),
            ParamSpec(
                name="order",
                kind="enum",
                label="Order",
                options=["asc", "desc"],
                default="asc",
            ),
        ],
        apply=_sort_by,
    ),
    Operation(
        id="keep_top_n",
        label="Keep top N rows",
        menu="Data",
        kind="data",
        params=[ParamSpec(name="n", kind="int", label="N", default=100)],
        apply=_keep_top_n,
    ),
    Operation(
        id="drop_column",
        label="Drop column",
        menu="Data",
        kind="data",
        params=[ParamSpec(name="column", kind="column", label="Column")],
        apply=_drop_column,
    ),
    Operation(
        id="rename_column",
        label="Rename column",
        menu="Data",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column", label="Column"),
            ParamSpec(name="new_name", kind="text", label="New name"),
        ],
        apply=_rename_column,
    ),
    # Filter ──────────────────────────────────────────────
    Operation(
        id="filter_range",
        label="Filter by range",
        menu="Filter",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column_numeric", label="Column"),
            ParamSpec(name="min", kind="number", label="Min", default=0),
            ParamSpec(name="max", kind="number", label="Max", default=100),
        ],
        apply=_filter_range,
    ),
    Operation(
        id="filter_equals",
        label="Filter by value (equals)",
        menu="Filter",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column_categorical", label="Column"),
            ParamSpec(name="value", kind="value_from_column", label="Value"),
        ],
        apply=_filter_equals,
    ),
    Operation(
        id="filter_in_values",
        label="Filter by multiple values (in)",
        menu="Filter",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column_categorical", label="Column"),
            ParamSpec(
                name="values", kind="multi_values_from_column", label="Values"
            ),
        ],
        apply=_filter_in_values,
    ),
    Operation(
        id="filter_text_contains",
        label="Filter by text contains",
        menu="Filter",
        kind="data",
        params=[
            ParamSpec(name="column", kind="column", label="Column"),
            ParamSpec(name="text", kind="text", label="Substring"),
        ],
        apply=_filter_text_contains,
    ),
    Operation(
        id="filter_not_null",
        label="Drop nulls in column",
        menu="Filter",
        kind="data",
        params=[ParamSpec(name="column", kind="column", label="Column")],
        apply=_filter_not_null,
    ),
    Operation(
        id="filter_null",
        label="Keep only nulls in column",
        menu="Filter",
        kind="data",
        params=[ParamSpec(name="column", kind="column", label="Column")],
        apply=_filter_null,
    ),
    # Group ───────────────────────────────────────────────
    Operation(
        id="group_by",
        label="Group by + aggregate",
        menu="Group",
        kind="data",
        params=[
            ParamSpec(name="by", kind="column", label="Group by"),
            ParamSpec(name="target", kind="column", label="Target column"),
            ParamSpec(
                name="agg",
                kind="enum",
                label="Aggregation",
                options=["count", "sum", "mean", "min", "max"],
                default="count",
            ),
        ],
        apply=_group_by,
    ),
    # Visualize ───────────────────────────────────────────
    Operation(
        id="viz_histogram",
        label="Histogram",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="column", kind="column_numeric", label="Column"),
            ParamSpec(name="bins", kind="int", label="Bins", default=30),
        ],
        apply=histogram,
    ),
    Operation(
        id="viz_scatter",
        label="Scatter",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="x", kind="column_numeric", label="X"),
            ParamSpec(name="y", kind="column_numeric", label="Y"),
        ],
        apply=scatter,
    ),
    Operation(
        id="viz_timeline",
        label="Timeline (line)",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="x", kind="column_temporal", label="X (time)"),
            ParamSpec(name="y", kind="column_numeric", label="Y"),
        ],
        apply=timeline,
    ),
    Operation(
        id="viz_bar_topn",
        label="Bar (top N)",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="column", kind="column_categorical", label="Column"),
            ParamSpec(name="n", kind="int", label="N", default=10),
        ],
        apply=bar_topn,
    ),
    Operation(
        id="viz_heatmap",
        label="Heatmap",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="x", kind="column_categorical", label="X"),
            ParamSpec(name="y", kind="column_categorical", label="Y"),
        ],
        apply=heatmap,
    ),
    Operation(
        id="viz_map",
        label="Map (lat/lon)",
        menu="Visualize",
        kind="viz",
        params=[
            ParamSpec(name="lat", kind="column_numeric", label="Latitude"),
            ParamSpec(name="lon", kind="column_numeric", label="Longitude"),
        ],
        apply=map_folium,
    ),
    # View ────────────────────────────────────────────────
    Operation(
        id="view_schema",
        label="Show schema",
        menu="View",
        kind="view",
        params=[],
        apply=_view_schema,
    ),
    Operation(
        id="view_row_count",
        label="Show row count",
        menu="View",
        kind="view",
        params=[],
        apply=_view_row_count,
    ),
]


def get_operation(op_id: str) -> Operation:
    for op in OPERATIONS:
        if op.id == op_id:
            return op
    raise KeyError(f"Unknown operation: {op_id!r}")


def operations_by_menu() -> dict[str, list[Operation]]:
    grouped: dict[str, list[Operation]] = {}
    for op in OPERATIONS:
        grouped.setdefault(op.menu, []).append(op)
    return grouped


def format_description(op: Operation, params: dict) -> str:
    """Human-readable lineage chip label for an applied data op."""
    if op.id == "sort_by":
        return f"Sort {params['column']} {params['order']}"
    if op.id == "keep_top_n":
        return f"Keep top {params['n']}"
    if op.id == "drop_column":
        return f"Drop {params['column']}"
    if op.id == "rename_column":
        return f"Rename {params['column']} → {params['new_name']}"
    if op.id == "filter_range":
        return f"{params['column']} ∈ [{params['min']}, {params['max']}]"
    if op.id == "filter_equals":
        return f"{params['column']} = {params['value']!r}"
    if op.id == "filter_in_values":
        vals = params.get("values") or []
        sample = ", ".join(str(v) for v in vals[:3])
        more = f" +{len(vals) - 3}" if len(vals) > 3 else ""
        return f"{params['column']} ∈ {{{sample}{more}}}"
    if op.id == "filter_text_contains":
        return f"{params['column']} contains {params['text']!r}"
    if op.id == "filter_not_null":
        return f"{params['column']} not null"
    if op.id == "filter_null":
        return f"{params['column']} is null"
    if op.id == "group_by":
        return f"Group by {params['by']} → {params['agg']}({params['target']})"
    return op.label
