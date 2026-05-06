"""Scatter plot — ECharts `scatter` series."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO_LIGHT,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def scatter(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]

    sub = df.select([x_col, y_col]).drop_nulls()
    points = list(zip(
        sub.get_column(x_col).to_list(),
        sub.get_column(y_col).to_list(),
    ))

    return {
        "title": title(f"{y_col} vs {x_col}"),
        "grid": base_grid(),
        "tooltip": {
            **base_tooltip(),
            "formatter": (
                "function(p){return p.value[0].toFixed(3)+', '+p.value[1].toFixed(3);}"
            ),
        },
        "xAxis": {"type": "value", "name": x_col,
                  "nameLocation": "middle", "nameGap": 28,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  **axis_style()},
        "yAxis": {"type": "value", "name": y_col,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  **axis_style()},
        "series": [{
            "type": "scatter",
            "data": points,
            "symbolSize": 7,
            "itemStyle": {"color": INDIGO_LIGHT, "opacity": 0.7,
                          "borderColor": "#4f46e5", "borderWidth": 0.5},
        }],
    }
