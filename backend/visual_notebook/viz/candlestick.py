"""Candlestick chart — ECharts `candlestick` series.

Requires date/time + open/high/low/close numeric columns.
"""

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
from visual_notebook.viz.timeline import _iso, _short_date


def candlestick(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    open_col: str = params["open"]
    close_col: str = params["close"]
    low_col: str = params["low"]
    high_col: str = params["high"]

    raw = df.select([x_col, open_col, close_col, low_col, high_col]).drop_nulls()
    sub = raw.sort(x_col)

    xs_native = sub.get_column(x_col).to_list()
    xs = [_iso(v) for v in xs_native]
    opens = sub.get_column(open_col).to_list()
    closes = sub.get_column(close_col).to_list()
    lows = sub.get_column(low_col).to_list()
    highs = sub.get_column(high_col).to_list()

    data = [[o, c, l, h] for o, c, l, h in zip(opens, closes, lows, highs)]
    n = len(data)

    subtitle_parts = [maybe_pluralise(n, "candle")]
    if xs_native:
        subtitle_parts.append(f"{_short_date(xs_native[0])} → {_short_date(xs_native[-1])}")

    return {
        "title": title(f"Candlestick: {close_col}", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {
            **base_tooltip(),
            "trigger": "axis",
            "formatter": (
                "{b0}<br/>"
                + f"Open: {{c0}}<br/>Close: {{c1}}<br/>Low: {{c2}}<br/>High: {{c3}}"
            ),
        },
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
        "yAxis": {
            "type": "value",
            **axis_name(close_col, gap=44),
            **axis_style(),
        },
        "series": [{
            "type": "candlestick",
            "data": data,
            "itemStyle": {
                "color": "#10b981",      # up / green
                "color0": "#ef4444",     # down / red
                "borderColor": "#10b981",
                "borderColor0": "#ef4444",
            },
        }],
        "dataZoom": [
            {
                "type": "slider",
                "xAxisIndex": 0,
                "bottom": 10,
                "height": 15,
                "show": n > 20,
                "start": max(0, 100 - (20 / max(1, n) * 100)) if n > 20 else 0,
                "end": 100,
            },
            {
                "type": "inside",
                "xAxisIndex": 0,
                "disabled": n <= 20,
            },
        ],
    }


METADATA = {
    "id": "viz_candlestick",
    "label": "Candlestick",
    "description": "OHLC financial chart — shows open, high, low, close over time.",
    "category": "temporal",
    "tags": ["candlestick", "ohlc", "finance", "stock", "price"],
    "icon": "candlestick-chart",
    "slots": [
        {"name": "x", "label": "Date", "accepts": "temporal"},
        {"name": "open", "label": "Open", "accepts": "numeric"},
        {"name": "close", "label": "Close", "accepts": "numeric"},
        {"name": "low", "label": "Low", "accepts": "numeric"},
        {"name": "high", "label": "High", "accepts": "numeric"},
    ],
}

apply = candlestick
