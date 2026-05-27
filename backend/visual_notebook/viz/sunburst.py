"""Sunburst chart — ECharts `sunburst` series.

Hierarchical ring chart. Uses a single category column and an optional
numeric value column. The category values become ring segments with size
proportional to their frequency (or sum of value).
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def sunburst(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    val_col: str | None = params.get("value")

    cols = [col]
    if val_col:
        cols.append(val_col)

    sub = df.select(cols).drop_nulls()

    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    if val_col:
        grouped = sub.group_by(col).agg(pl.col(val_col).sum().alias("v"))
        val_label = f"Sum of {val_col}"
    else:
        grouped = sub.group_by(col).len(name="v")
        val_label = "Count"

    grouped = grouped.sort("v", descending=True)

    data = [
        {"name": str(row[0]), "value": float(row[1])}
        for row in grouped.iter_rows()
    ]

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title(f"Sunburst: {col}", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {**base_tooltip(), "formatter": "{b}: {c}"},
        "series": [{
            "type": "sunburst",
            "data": data,
            "radius": ["20%", "90%"],
            "label": {
                "rotate": "radial",
                "color": "#fff",
                "fontSize": 10,
                "fontWeight": "bold",
            },
            "itemStyle": {
                "borderColor": "#fff",
                "borderWidth": 2,
                "borderRadius": 4,
            },
            "color": COLORS,
        }],
    }


METADATA = {
    "id": "viz_sunburst",
    "label": "Sunburst",
    "description": "Visualizes hierarchical breakdown as concentric proportional rings.",
    "category": "hierarchy",
    "tags": ["sunburst", "hierarchy", "rings", "proportion", "nested"],
    "icon": "sun",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = sunburst
