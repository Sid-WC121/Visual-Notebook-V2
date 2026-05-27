"""Grouped (clustered) bar chart — side-by-side bars per category."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def grouped_bar(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    group_col: str = params["group"]
    y_col: str | None = params.get("y")

    cols = [x_col, group_col]
    if y_col:
        cols.append(y_col)

    sub = df.select(cols).drop_nulls()

    if y_col:
        grouped = sub.group_by([x_col, group_col]).agg(pl.col(y_col).sum().alias("v"))
        val_label = f"Sum of {y_col}"
    else:
        grouped = sub.group_by([x_col, group_col]).len(name="v")
        val_label = "Count"

    grouped = grouped.sort("v", descending=True)

    x_values = sorted(set(sub.get_column(x_col).cast(pl.Utf8).to_list()))
    group_values = sorted(set(sub.get_column(group_col).cast(pl.Utf8).to_list()))[:10]

    series = []
    for i, g in enumerate(group_values):
        gdata = grouped.filter(pl.col(group_col).cast(pl.Utf8) == g)
        val_map = {str(row[x_col]): float(row["v"]) for row in gdata.iter_rows(named=True)}
        series.append({
            "name": g,
            "type": "bar",
            "data": [val_map.get(x, 0) for x in x_values],
            "itemStyle": {"borderRadius": [3, 3, 0, 0]},
        })

    return {
        "_x": x_col,
        "title": title(f"Grouped Bar: {x_col} by {group_col}", val_label),
        "grid": {**base_grid(has_subtitle=True), "bottom": 70},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "legend": {"type": "scroll", "bottom": 10, "textStyle": {"color": "#64748b", "fontFamily": SANS}},
        "xAxis": {
            "type": "category",
            "data": x_values,
            **axis_name(x_col, gap=50),
            "axisLabel": {
                "interval": max(0, len(x_values) // 10),
                "rotate": 30,
                "color": "#64748b",
                "fontSize": 10,
                "fontFamily": SANS,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": {"type": "value", **axis_name(val_label, gap=44), **axis_style()},
        "series": series,
        "color": COLORS,
        "dataZoom": [
            {
                "type": "slider",
                "xAxisIndex": 0,
                "bottom": 40,
                "height": 15,
                "show": len(x_values) > 15,
                "start": 0,
                "end": min(100, (15 / max(1, len(x_values)) * 100)) if len(x_values) > 15 else 100,
            },
            {"type": "inside", "xAxisIndex": 0, "disabled": len(x_values) <= 15},
        ],
    }


METADATA = {
    "id": "viz_grouped_bar",
    "label": "Grouped Bar",
    "description": "Side-by-side bars comparing groups within each category.",
    "category": "comparison",
    "tags": ["grouped", "clustered", "bar", "side-by-side", "comparison"],
    "icon": "bar-chart-4",
    "slots": [
        {"name": "x", "label": "X Axis", "accepts": "any"},
        {"name": "group", "label": "Group By", "accepts": "categorical"},
        {"name": "y", "label": "Y Value", "accepts": "numeric", "optional": True},
    ],
}

apply = grouped_bar
