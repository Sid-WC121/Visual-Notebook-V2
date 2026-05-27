"""Simple vertical bar chart — ECharts `bar` series."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)


def bar(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str | None = params.get("y")

    cols = [x_col]
    if y_col:
        cols.append(y_col)

    sub = df.select(cols).drop_nulls()
    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    if y_col:
        grouped = sub.group_by(x_col).agg(pl.col(y_col).sum().alias("v")).sort("v", descending=True)
        val_label = f"Sum of {y_col}"
    else:
        grouped = sub.group_by(x_col).len(name="v").sort("v", descending=True)
        val_label = "Count"

    x_data = grouped.get_column(x_col).cast(pl.Utf8).to_list()
    y_data = grouped.get_column("v").to_list()

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_x": x_col,
        "title": title(f"Bar: {x_col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "bottom": 70},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {
            "type": "category",
            "data": x_data,
            **axis_name(x_col, gap=50),
            "axisLabel": {
                "interval": max(0, len(x_data) // 12),
                "rotate": 30,
                "color": "#64748b",
                "fontSize": 10,
                "fontFamily": SANS,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": {"type": "value", **axis_name(val_label, gap=44), **axis_style()},
        "series": [{
            "type": "bar",
            "data": y_data,
            "itemStyle": {"color": INDIGO, "borderRadius": [4, 4, 0, 0]},
            "barCategoryGap": "20%",
        }],
        "dataZoom": [
            {
                "type": "slider",
                "xAxisIndex": 0,
                "bottom": 10,
                "height": 15,
                "show": len(x_data) > 20,
                "start": 0,
                "end": min(100, (20 / max(1, len(x_data)) * 100)) if len(x_data) > 20 else 100,
            },
            {"type": "inside", "xAxisIndex": 0, "disabled": len(x_data) <= 20},
        ],
    }


METADATA = {
    "id": "viz_bar",
    "label": "Bar Chart",
    "description": "Vertical bars comparing values across categories.",
    "category": "comparison",
    "tags": ["bar", "vertical", "categories", "comparison", "ranking"],
    "icon": "bar-chart-3",
    "slots": [
        {"name": "x", "label": "X (category)", "accepts": "any"},
        {"name": "y", "label": "Y (numeric, optional)", "accepts": "numeric", "optional": True},
    ],
    "supports_filter": True,
    "filter_hint": "Click on a bar to filter by that category.",
}

apply = bar
