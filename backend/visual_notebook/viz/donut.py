"""Donut chart — ECharts `pie` series with inner radius."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import base_tooltip, maybe_pluralise, title

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def donut(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    try:
        n: int = int(params.get("n", 8))
    except (ValueError, TypeError):
        n = 8

    raw = df.select([col]).drop_nulls()
    total = len(df)
    plotted = len(raw)
    dropped = total - plotted

    counts = raw.group_by(col).len(name="count").sort("count", descending=True)
    top = counts.head(n)
    if len(counts) > n:
        other_count = counts.tail(len(counts) - n).select(pl.col("count").sum()).item()
        other_row = pl.DataFrame({col: ["Other"], "count": [other_count]}, schema=top.schema)
        top = pl.concat([top, other_row])

    data = [{"name": str(row[0]), "value": row[1]} for row in top.iter_rows()]

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"Donut: {col}", " · ".join(subtitle_parts)),
        "tooltip": {**base_tooltip(), "formatter": "{b}: {c} ({d}%)"},
        "legend": {
            "orient": "vertical", "right": 10, "top": "middle",
            "textStyle": {"color": "#64748b", "fontSize": 12, "fontFamily": "-apple-system, system-ui, 'Segoe UI', Roboto, sans-serif"},
        },
        "series": [{
            "type": "pie",
            "radius": ["45%", "75%"],
            "center": ["40%", "50%"],
            "avoidLabelOverlap": False,
            "itemStyle": {"borderRadius": 6, "borderColor": "#fff", "borderWidth": 2},
            "color": COLORS,
            "label": {"show": False, "position": "center"},
            "emphasis": {
                "label": {"show": True, "fontSize": 18, "fontWeight": "bold", "formatter": "{b}\n{d}%"}
            },
            "labelLine": {"show": False},
            "data": data,
        }],
    }


METADATA = {
    "id": "viz_donut",
    "label": "Donut Chart",
    "description": "Hollow pie chart showing proportions with a hole in the center.",
    "category": "distribution",
    "tags": ["donut", "pie", "proportion", "ring", "categorical"],
    "icon": "pie-chart",
    "slots": [
        {"name": "column", "label": "Categorical column", "accepts": "categorical"},
    ],
    "extras": [
        {"name": "n", "label": "Top N", "type": "number", "default": 8, "min": 2, "max": 20},
    ],
    "supports_filter": True,
    "filter_hint": "Click on a slice to filter by that category.",
}

apply = donut
