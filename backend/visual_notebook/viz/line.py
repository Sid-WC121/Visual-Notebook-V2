"""Simple line chart — ECharts `line` series with categorical x-axis."""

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
    maybe_pluralise,
    title,
)


def line(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]
    smooth: bool = params.get("smooth", False)

    sub = df.select([x_col, y_col]).drop_nulls().sort(x_col)
    xs = sub.get_column(x_col).cast(pl.Utf8).to_list()
    ys = sub.get_column(y_col).to_list()
    n = len(xs)

    subtitle_parts = [maybe_pluralise(n, "point")]

    return {
        "_x": x_col,
        "title": title(f"{y_col} by {x_col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "bottom": 70},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {
            "type": "category",
            "data": xs,
            **axis_name(x_col, gap=50),
            "axisLabel": {
                "interval": max(0, n // 12),
                "rotate": 30,
                "color": "#64748b",
                "fontSize": 10,
                "fontFamily": SANS,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": {"type": "value", **axis_name(y_col, gap=44), **axis_style()},
        "series": [{
            "type": "line",
            "data": ys,
            "lineStyle": {"color": INDIGO, "width": 2.5},
            "itemStyle": {"color": INDIGO_LIGHT, "borderColor": INDIGO, "borderWidth": 1.5},
            "symbol": "circle",
            "symbolSize": 6,
            "smooth": smooth,
        }],
        "dataZoom": [
            {
                "type": "slider",
                "xAxisIndex": 0,
                "bottom": 10,
                "height": 15,
                "show": n > 30,
                "start": 0,
                "end": min(100, (30 / max(1, n) * 100)) if n > 30 else 100,
            },
            {"type": "inside", "xAxisIndex": 0, "disabled": n <= 30},
        ],
    }


METADATA = {
    "id": "viz_line",
    "label": "Line Chart",
    "description": "Connects data points with a line across categories.",
    "category": "comparison",
    "tags": ["line", "trend", "categories", "sequential"],
    "icon": "line-chart",
    "slots": [
        {"name": "x", "label": "X (category)", "accepts": "any"},
        {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "smooth", "label": "Smooth curve", "type": "select", "default": "false", "options": ["true", "false"]},
    ],
    "supports_filter": True,
    "filter_hint": "Click on a point to filter by that category.",
}

apply = line
