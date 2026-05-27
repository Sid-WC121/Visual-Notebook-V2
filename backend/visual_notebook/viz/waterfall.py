"""Waterfall chart — shows cumulative positive / negative changes."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    EMERALD,
    INDIGO,
    PINK,
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    fmt_num,
    maybe_pluralise,
    title,
)


def waterfall(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    val_col: str = params["value"]

    sub = df.select([col, val_col]).drop_nulls()
    sub = sub.sort(val_col, descending=True)

    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    categories = sub.get_column(col).cast(pl.Utf8).to_list()[:20]
    values = sub.get_column(val_col).to_list()[:20]

    # Build waterfall data: each bar rises from previous total
    cumulative = 0
    help_data = []
    main_data = []
    colors = []
    for v in values:
        help_data.append(cumulative)
        main_data.append(v)
        colors.append(EMERALD if v >= 0 else PINK)
        cumulative += v

    subtitle_parts = [maybe_pluralise(plotted, "row"), f"total: {fmt_num(cumulative)}"]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"Waterfall: {val_col} by {col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "bottom": 70},
        "tooltip": {
            **base_tooltip(),
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
        },
        "xAxis": {
            "type": "category",
            "data": categories,
            **axis_name(col, gap=50),
            "axisLabel": {
                "interval": 0,
                "rotate": 35,
                "color": "#64748b",
                "fontSize": 9,
                "fontFamily": SANS,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
            "splitLine": {"show": False},
        },
        "yAxis": {"type": "value", **axis_name(val_col, gap=44), **axis_style()},
        "series": [
            {
                "name": "base",
                "type": "bar",
                "stack": "total",
                "itemStyle": {"borderColor": "transparent", "color": "transparent"},
                "emphasis": {"itemStyle": {"borderColor": "transparent", "color": "transparent"}},
                "data": help_data,
            },
            {
                "name": "change",
                "type": "bar",
                "stack": "total",
                "itemStyle": {"color": INDIGO, "borderRadius": [3, 3, 0, 0]},
                "data": [{"value": v, "itemStyle": {"color": c}} for v, c in zip(main_data, colors)],
            },
        ],
    }


METADATA = {
    "id": "viz_waterfall",
    "label": "Waterfall",
    "description": "Cumulative bar chart showing incremental positive and negative changes.",
    "category": "comparison",
    "tags": ["waterfall", "cumulative", "incremental", "changes", "finance"],
    "icon": "bar-chart-3",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value (numeric)", "accepts": "numeric"},
    ],
}

apply = waterfall
