"""Gauge chart — ECharts `gauge` series.

Shows the average (or latest) value of a numeric column on a dial.
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    base_grid,
    base_tooltip,
    fmt_num,
    title,
)


def gauge(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    try:
        min_val: float = float(params.get("min", 0))
    except (ValueError, TypeError):
        min_val = 0.0
    try:
        max_val: float = float(params.get("max", 100))
    except (ValueError, TypeError):
        max_val = 100.0

    series = df.get_column(col)
    nulls = int(series.null_count())
    valid = series.drop_nulls()

    if len(valid) == 0:
        return _empty(f"Gauge: {col}", "no values")

    avg = float(valid.mean())
    mn = float(valid.min())
    mx = float(valid.max())

    # Auto-scale max if not set or if data exceeds it
    if max_val <= min_val:
        max_val = max(1, mx * 1.2)
    if mx > max_val:
        max_val = mx * 1.1

    return {
        "title": title(
            f"Gauge: {col}",
            f"avg {fmt_num(avg)} · min {fmt_num(mn)} · max {fmt_num(mx)}",
        ),
        "grid": base_grid(has_subtitle=True),
        "tooltip": base_tooltip(),
        "series": [{
            "type": "gauge",
            "startAngle": 200,
            "endAngle": -20,
            "min": min_val,
            "max": max_val,
            "splitNumber": 10,
            "itemStyle": {"color": "#4f46e5"},
            "progress": {"show": True, "width": 18},
            "pointer": {"show": True, "width": 6},
            "axisLine": {"lineStyle": {"width": 18}},
            "axisTick": {"distance": -25, "length": 8, "lineStyle": {"color": "#fff", "width": 2}},
            "splitLine": {"distance": -30, "length": 14, "lineStyle": {"color": "#fff", "width": 3}},
            "axisLabel": {"color": "#64748b", "distance": 24, "fontSize": 11},
            "anchor": {"show": True, "size": 20, "itemStyle": {"borderColor": "#4f46e5", "borderWidth": 2}},
            "title": {"show": True, "offsetCenter": [0, "60%"], "fontSize": 14, "color": "#334155"},
            "detail": {
                "valueAnimation": True,
                "fontSize": 28,
                "color": "#0f172a",
                "offsetCenter": [0, "40%"],
                "formatter": "{value}",
            },
            "data": [{"value": round(avg, 2), "name": col}],
        }],
    }


def _empty(title_text: str, subtitle: str) -> dict:
    return {
        "title": title(title_text, subtitle),
        "graphic": [{
            "type": "text",
            "left": "center", "top": "middle",
            "style": {
                "text": "no data",
                "fill": "#94a3b8",
                "font": "12px ui-monospace, Menlo, monospace",
            },
        }],
    }


METADATA = {
    "id": "viz_gauge",
    "label": "Gauge",
    "description": "Shows the average value of a numeric column on a dial gauge.",
    "category": "comparison",
    "tags": ["gauge", "dial", "kpi", "single-value", "metric"],
    "icon": "gauge",
    "slots": [
        {"name": "column", "label": "Numeric column", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "min", "label": "Min", "type": "number", "default": 0},
        {"name": "max", "label": "Max", "type": "number", "default": 100},
    ],
}

apply = gauge
