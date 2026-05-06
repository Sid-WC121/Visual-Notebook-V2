"""Timeline — ECharts `line` series over a temporal x-axis."""

from __future__ import annotations

from datetime import date, datetime, time

import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    INDIGO_LIGHT,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def timeline(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]

    sub = df.select([x_col, y_col]).drop_nulls().sort(x_col)
    xs = [_iso(v) for v in sub.get_column(x_col).to_list()]
    ys = sub.get_column(y_col).to_list()
    points = list(zip(xs, ys))

    return {
        "title": title(f"{y_col} over {x_col}"),
        "grid": base_grid(),
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {"type": "time", "name": x_col,
                  "nameLocation": "middle", "nameGap": 28,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  **axis_style()},
        "yAxis": {"type": "value", "name": y_col,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  **axis_style()},
        "series": [{
            "type": "line",
            "data": points,
            "lineStyle": {"color": INDIGO, "width": 2},
            "itemStyle": {"color": INDIGO_LIGHT},
            "symbol": "circle",
            "symbolSize": 5,
            "smooth": False,
        }],
    }


def _iso(v) -> str:
    if isinstance(v, (date, datetime, time)):
        return v.isoformat()
    return str(v)
