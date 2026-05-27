"""Combo chart — bar + line on dual Y-axes for comparing magnitude and rate."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    INDIGO_LIGHT,
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def combo(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    bar_col: str = params["bar"]
    line_col: str = params["line"]

    sub = df.select([x_col, bar_col, line_col]).drop_nulls().sort(x_col)
    xs = sub.get_column(x_col).cast(pl.Utf8).to_list()
    bar_vals = sub.get_column(bar_col).to_list()
    line_vals = sub.get_column(line_col).to_list()
    n = len(xs)

    return {
        "title": title(f"{bar_col} & {line_col} by {x_col}", f"{n} points"),
        "grid": {**base_grid(has_subtitle=True), "bottom": 70},
        "tooltip": {**base_tooltip(), "trigger": "axis", "axisPointer": {"type": "cross"}},
        "legend": {"bottom": 10, "textStyle": {"color": "#64748b", "fontFamily": SANS}},
        "xAxis": {
            "type": "category",
            "data": xs,
            **axis_name(x_col, gap=50),
            "axisLabel": {
                "interval": max(0, n // 10),
                "rotate": 30,
                "color": "#64748b",
                "fontSize": 10,
                "fontFamily": SANS,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": [
            {"type": "value", **axis_name(bar_col, gap=44), **axis_style(), "position": "left"},
            {"type": "value", **axis_name(line_col, gap=44), **axis_style(), "position": "right", "splitLine": {"show": False}},
        ],
        "series": [
            {
                "name": bar_col,
                "type": "bar",
                "data": bar_vals,
                "itemStyle": {"color": INDIGO, "borderRadius": [3, 3, 0, 0]},
                "barCategoryGap": "25%",
            },
            {
                "name": line_col,
                "type": "line",
                "yAxisIndex": 1,
                "data": line_vals,
                "lineStyle": {"color": INDIGO_LIGHT, "width": 2.5},
                "itemStyle": {"color": INDIGO_LIGHT, "borderColor": "#f59e0b", "borderWidth": 1.5},
                "symbol": "circle",
                "symbolSize": 6,
                "smooth": False,
            },
        ],
    }


METADATA = {
    "id": "viz_combo",
    "label": "Combo",
    "description": "Dual-axis chart: bars for magnitude + line for a second metric.",
    "category": "comparison",
    "tags": ["combo", "dual-axis", "bar-line", "mixed", "two-metrics"],
    "icon": "bar-chart-4",
    "slots": [
        {"name": "x", "label": "X (category)", "accepts": "any"},
        {"name": "bar", "label": "Bar value", "accepts": "numeric"},
        {"name": "line", "label": "Line value", "accepts": "numeric"},
    ],
}

apply = combo
