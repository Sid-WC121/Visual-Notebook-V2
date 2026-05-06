"""Histogram — ECharts `bar` series with manually computed bins."""

from __future__ import annotations

import numpy as np
import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def histogram(df: pl.DataFrame, params: dict) -> dict:
    column: str = params["column"]
    bins: int = max(2, int(params.get("bins", 30)))

    values = df.get_column(column).drop_nulls().to_numpy()
    if values.size == 0:
        return _empty(f"Histogram of {column} (no data)")

    counts, edges = np.histogram(values, bins=bins)
    labels = [f"{edges[i]:.4g} – {edges[i + 1]:.4g}" for i in range(bins)]

    return {
        "title": title(f"Histogram of {column}"),
        "grid": base_grid(),
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {
            "type": "category",
            "data": labels,
            "name": column,
            "nameLocation": "middle",
            "nameGap": 32,
            "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
            "axisLabel": {"interval": _label_interval(bins), "rotate": 0,
                          "color": "#9a9aa8", "fontSize": 10},
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": {
            "type": "value",
            "name": "count",
            "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
            **axis_style(),
        },
        "series": [{
            "type": "bar",
            "data": counts.tolist(),
            "itemStyle": {"color": INDIGO, "borderRadius": [3, 3, 0, 0]},
            "barCategoryGap": "10%",
        }],
    }


def _label_interval(bins: int) -> int:
    return max(0, bins // 12)


def _empty(text: str) -> dict:
    return {
        "title": title(text),
        "graphic": [{
            "type": "text",
            "left": "center", "top": "middle",
            "style": {"text": "no data", "fill": "#6a6a78", "font": "12px monospace"},
        }],
    }
