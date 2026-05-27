"""Sankey diagram — ECharts `sankey` series.

Shows flow from source categories to target categories.
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    SANS,
    base_grid,
    base_tooltip,
    fmt_count,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def sankey(df: pl.DataFrame, params: dict) -> dict:
    source_col: str = params["source"]
    target_col: str = params["target"]
    value_col: str | None = params.get("value")

    cols = [source_col, target_col]
    if value_col:
        cols.append(value_col)

    sub = df.select(cols).drop_nulls()
    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    if value_col:
        grouped = sub.group_by([source_col, target_col]).agg(
            pl.col(value_col).sum().alias("v")
        )
    else:
        grouped = sub.group_by([source_col, target_col]).len(name="v")

    nodes_set: set[str] = set()
    links = []
    for row in grouped.iter_rows(named=True):
        src = str(row[source_col])
        tgt = str(row[target_col])
        val = float(row["v"])
        nodes_set.add(src)
        nodes_set.add(tgt)
        links.append({"source": src, "target": tgt, "value": val})

    nodes = [{"name": n} for n in sorted(nodes_set)]

    subtitle_parts = [f"{len(nodes)} nodes, {len(links)} links"]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title("Sankey Flow", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {**base_tooltip(), "trigger": "item", "formatter": "{b}: {c}"},
        "series": [{
            "type": "sankey",
            "data": nodes,
            "links": links,
            "emphasis": {"focus": "adjacency"},
            "lineStyle": {"color": "gradient", "curveness": 0.5},
            "label": {
                "color": "#334155",
                "fontSize": 11,
                "fontFamily": SANS,
                "fontWeight": 500,
            },
            "color": COLORS,
        }],
    }


METADATA = {
    "id": "viz_sankey",
    "label": "Sankey",
    "description": "Shows flow from source categories to target categories.",
    "category": "flow",
    "tags": ["sankey", "flow", "links", "nodes", "alluvial"],
    "icon": "git-branch",
    "slots": [
        {"name": "source", "label": "Source", "accepts": "categorical"},
        {"name": "target", "label": "Target", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = sankey
