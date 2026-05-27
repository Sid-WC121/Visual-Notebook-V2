"""Radar chart — ECharts `radar` series.

Expects long-format data:
  - one categorical column for the series (e.g. product)
  - one categorical column for the dimension/indicator (e.g. metric)
  - one numeric column for the value
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    SANS,
    base_grid,
    base_tooltip,
    fmt_num,
    title,
)

COLORS = [
    "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b", "#ef4444",
    "#8b5cf6", "#ec4899", "#f97316", "#84cc16", "#06b6d4",
]


def radar(df: pl.DataFrame, params: dict) -> dict:
    series_col: str = params["series"]
    dimension_col: str = params["dimension"]
    value_col: str = params["value"]
    shape: str = params.get("shape", "polygon")

    sub = df.select([series_col, dimension_col, value_col]).drop_nulls()

    # Get unique dimensions sorted by max value so the most impactful are first
    dim_stats = (
        sub.group_by(dimension_col)
        .agg(pl.col(value_col).max().alias("max_v"))
        .sort("max_v", descending=True)
    )
    dimensions = dim_stats.get_column(dimension_col).cast(pl.Utf8).to_list()
    if not dimensions:
        return _empty("Radar", "no data")

    dim_set = set(dimensions)

    # Compute indicator max values for scaling
    max_vals = {
        row[dimension_col]: float(row["max_v"])
        for row in dim_stats.iter_rows(named=True)
    }

    # Build series data — one entry per series_col value
    series_names = sub.get_column(series_col).cast(pl.Utf8).unique().to_list()
    series_data = []
    for sname in series_names[:10]:  # cap at 10 series for readability
        srows = sub.filter(pl.col(series_col).cast(pl.Utf8) == sname)
        # Build value list aligned with dimensions
        value_map = {
            str(row[dimension_col]): float(row[value_col])
            for row in srows.iter_rows(named=True)
            if row[dimension_col] in dim_set
        }
        values = [value_map.get(d, 0) for d in dimensions]
        series_data.append({
            "name": sname,
            "value": values,
            "lineStyle": {"width": 2},
            "symbol": "circle",
            "symbolSize": 6,
        })

    return {
        "title": title(
            f"Radar: {value_col}",
            f"{len(series_names)} series · {len(dimensions)} dimensions",
        ),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {**base_tooltip(), "trigger": "item"},
        "legend": {
            "type": "scroll",
            "bottom": 10,
            "textStyle": {"color": "#64748b", "fontSize": 11, "fontFamily": SANS},
        },
        "radar": {
            "indicator": [
                {"name": d, "max": max(1, max_vals.get(d, 1) * 1.1)}
                for d in dimensions
            ],
            "shape": shape,
            "splitArea": {"areaStyle": {"color": ["#f8fafc", "#f1f5f9"]}},
            "axisLine": {"lineStyle": {"color": "#cbd5e1"}},
            "splitLine": {"lineStyle": {"color": "#e2e8f0"}},
            "name": {
                "textStyle": {
                    "color": "#334155",
                    "fontSize": 11,
                    "fontFamily": SANS,
                    "fontWeight": 500,
                }
            },
        },
        "series": [{
            "type": "radar",
            "data": series_data,
            "color": COLORS,
            "areaStyle": {"opacity": 0.15},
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
    "id": "viz_radar",
    "label": "Radar",
    "description": "Compares categories across multiple dimensions on a spider-web chart.",
    "category": "comparison",
    "tags": ["radar", "spider", "dimensions", "comparison", "multivariate"],
    "icon": "radar",
    "slots": [
        {"name": "series", "label": "Series", "accepts": "categorical"},
        {"name": "dimension", "label": "Dimension", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "shape", "label": "Shape", "type": "select", "default": "polygon", "options": ["polygon", "circle"]},
    ],
}

apply = radar
