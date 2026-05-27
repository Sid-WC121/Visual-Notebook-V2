"""Step line chart — ECharts `line` series with step interpolation."""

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


def step_line(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]
    step_type: str = params.get("step_type", "middle")

    sub = df.select([x_col, y_col]).drop_nulls().sort(x_col)
    xs = sub.get_column(x_col).cast(pl.Utf8).to_list()
    ys = sub.get_column(y_col).to_list()
    n = len(xs)

    subtitle_parts = [maybe_pluralise(n, "point")]

    return {
        "_x": x_col,
        "title": title(f"Step: {y_col} by {x_col}", " · ".join(subtitle_parts)),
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
            "step": step_type,
            "lineStyle": {"color": INDIGO, "width": 2.5},
            "itemStyle": {"color": INDIGO_LIGHT, "borderColor": INDIGO, "borderWidth": 1.5},
            "symbol": "circle",
            "symbolSize": 5,
            "areaStyle": {"color": "rgba(79,70,229,0.08)"},
        }],
    }


METADATA = {
    "id": "viz_step_line",
    "label": "Step Line",
    "description": "Line chart with step-wise jumps instead of diagonal connections.",
    "category": "comparison",
    "tags": ["step", "line", "stairs", "categorical", "discrete"],
    "icon": "activity",
    "slots": [
        {"name": "x", "label": "X (category)", "accepts": "any"},
        {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "step_type", "label": "Step position", "type": "select", "default": "middle", "options": ["start", "middle", "end"]},
    ],
    "supports_filter": True,
    "filter_hint": "Click on a point to filter by that category.",
}

apply = step_line
