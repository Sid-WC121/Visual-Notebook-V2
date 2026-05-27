"""Polar bar (rose chart) — ECharts `bar` series on polar coordinates."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    SANS,
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def polar_bar(df: pl.DataFrame, params: dict) -> dict:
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
        grouped = sub.group_by(col).agg(pl.col(val_col).sum().alias("v")).sort("v", descending=True)
    else:
        grouped = sub.group_by(col).len(name="v").sort("v", descending=True)

    categories = grouped.get_column(col).cast(pl.Utf8).to_list()
    values = grouped.get_column("v").to_list()

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"Rose: {col}", " · ".join(subtitle_parts)),
        "tooltip": {**base_tooltip(), "trigger": "axis", "axisPointer": {"type": "cross"}},
        "grid": base_grid(has_subtitle=True),
        "polar": {"radius": [30, "80%"]},
        "angleAxis": {
            "type": "category",
            "data": categories,
            "axisLabel": {"color": "#64748b", "fontSize": 10, "fontFamily": SANS},
            "startAngle": 75,
        },
        "radiusAxis": {},
        "series": [{
            "type": "bar",
            "data": values,
            "coordinateSystem": "polar",
            "label": {"show": True, "position": "middle", "formatter": "{b}"},
            "itemStyle": {"borderRadius": 4},
            "color": COLORS,
        }],
        "animationDuration": 2000,
    }


METADATA = {
    "id": "viz_polar_bar",
    "label": "Rose Chart",
    "description": "Circular bar chart — bars radiate from the center like a rose.",
    "category": "distribution",
    "tags": ["rose", "polar", "radial", "circular", "bar"],
    "icon": "sun",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = polar_bar
