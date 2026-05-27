"""Force-directed graph — ECharts `graph` series with force layout.

Shows relationships between nodes with optional edge weights.
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    SANS,
    base_grid,
    base_tooltip,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def graph(df: pl.DataFrame, params: dict) -> dict:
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

    # Build unique node list
    nodes_set: set[str] = set()
    for row in grouped.iter_rows(named=True):
        nodes_set.add(str(row[source_col]))
        nodes_set.add(str(row[target_col]))

    # Categorize nodes by their first connection's source group
    node_categories: dict[str, int] = {}
    category_names: list[str] = []
    for row in grouped.iter_rows(named=True):
        src = str(row[source_col])
        if src not in node_categories:
            node_categories[src] = len(category_names)
            category_names.append(src)

    nodes = []
    for name in sorted(nodes_set):
        cat = node_categories.get(name, 0)
        nodes.append({
            "name": name,
            "symbolSize": 20,
            "category": cat,
            "label": {"show": True, "fontSize": 10, "fontFamily": SANS},
        })

    links = []
    for row in grouped.iter_rows(named=True):
        src = str(row[source_col])
        tgt = str(row[target_col])
        val = float(row["v"])
        link = {"source": src, "target": tgt}
        if value_col:
            link["value"] = val
        links.append(link)

    subtitle_parts = [f"{len(nodes)} nodes, {len(links)} edges"]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title("Network Graph", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {**base_tooltip(), "formatter": "{b}"},
        "legend": {
            "data": category_names[:10],
            "bottom": 10,
            "textStyle": {"color": "#64748b", "fontSize": 10, "fontFamily": SANS},
        },
        "series": [{
            "type": "graph",
            "layout": "force",
            "data": nodes,
            "links": links,
            "categories": [{"name": n} for n in category_names[:10]],
            "roam": True,
            "label": {"show": True, "position": "right"},
            "lineStyle": {"color": "source", "curveness": 0.1},
            "emphasis": {"focus": "adjacency", "lineStyle": {"width": 4}},
            "force": {"repulsion": 200, "edgeLength": 80},
            "color": COLORS,
        }],
    }


METADATA = {
    "id": "viz_graph",
    "label": "Network Graph",
    "description": "Force-directed graph showing relationships between entities.",
    "category": "relationship",
    "tags": ["graph", "network", "force", "nodes", "edges", "relationships"],
    "icon": "network",
    "slots": [
        {"name": "source", "label": "Source", "accepts": "categorical"},
        {"name": "target", "label": "Target", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = graph
