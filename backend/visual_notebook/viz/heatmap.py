"""2-D categorical heatmap (count of rows per (x, y) pair)."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    HEATMAP_PALETTE,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def heatmap(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]

    grouped = (
        df.group_by([x_col, y_col])
          .agg(pl.len().alias("count"))
    )
    x_values = sorted({v for v in grouped.get_column(x_col).cast(pl.Utf8).to_list()})
    y_values = sorted({v for v in grouped.get_column(y_col).cast(pl.Utf8).to_list()})

    x_index = {v: i for i, v in enumerate(x_values)}
    y_index = {v: i for i, v in enumerate(y_values)}

    data: list[list] = []
    max_count = 0
    for row in grouped.iter_rows(named=True):
        x = str(row[x_col])
        y = str(row[y_col])
        c = int(row["count"])
        max_count = max(max_count, c)
        data.append([x_index[x], y_index[y], c])

    return {
        "title": title(f"{y_col} × {x_col}"),
        "grid": {**base_grid(), "left": 120, "right": 60, "bottom": 60},
        "tooltip": {**base_tooltip(), "position": "top",
                    "formatter": (
                        "function(p){return '<b>'+p.value[2]+'</b> rows';}"
                    )},
        "xAxis": {"type": "category", "data": x_values,
                  "name": x_col, "nameLocation": "middle", "nameGap": 32,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  "splitArea": {"show": True}, **axis_style()},
        "yAxis": {"type": "category", "data": y_values,
                  "name": y_col,
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  "splitArea": {"show": True}, **axis_style()},
        "visualMap": {
            "min": 0,
            "max": max_count or 1,
            "calculable": True,
            "orient": "vertical",
            "right": 8,
            "top": "center",
            "inRange": {"color": HEATMAP_PALETTE},
            "textStyle": {"color": "#c8c8d0", "fontSize": 11},
        },
        "series": [{
            "type": "heatmap",
            "data": data,
            "label": {"show": False},
            "emphasis": {
                "itemStyle": {"shadowBlur": 10, "shadowColor": "rgba(99,102,241,0.5)"}
            },
        }],
    }
