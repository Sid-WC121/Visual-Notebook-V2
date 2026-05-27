"""Lollipop chart — scatter + line segments as a modern bar alternative."""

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


def lollipop(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    val_col: str | None = params.get("value")

    cols = [col]
    if val_col:
        cols.append(val_col)

    sub = df.select(cols).drop_nulls()
    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    if val_col:
        grouped = sub.group_by(col).agg(pl.col(val_col).sum().alias("v")).sort("v", descending=True)
    else:
        grouped = sub.group_by(col).len(name="v").sort("v", descending=True)

    categories = grouped.get_column(col).cast(pl.Utf8).to_list()[:20]
    values = grouped.get_column("v").to_list()[:20]

    # Reverse for horizontal layout
    categories = categories[::-1]
    values = values[::-1]

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"Lollipop: {col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "left": 130, "right": 40},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {"type": "value", **axis_name(val_col or "count"), **axis_style()},
        "yAxis": {
            "type": "category",
            "data": categories,
            "axisLabel": {"color": "#0f172a", "fontSize": 11, "fontFamily": SANS, "fontWeight": 500},
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "series": [
            {
                "type": "bar",
                "data": values,
                "barWidth": 2,
                "itemStyle": {"color": INDIGO, "borderRadius": [0, 1, 1, 0]},
                "z": 1,
            },
            {
                "type": "scatter",
                "data": values,
                "symbolSize": 12,
                "itemStyle": {"color": INDIGO_LIGHT, "borderColor": INDIGO, "borderWidth": 2},
                "z": 2,
            },
        ],
    }


METADATA = {
    "id": "viz_lollipop",
    "label": "Lollipop",
    "description": "Modern bar alternative — thin lines ending in circles.",
    "category": "comparison",
    "tags": ["lollipop", "modern", "minimal", "ranking", "horizontal"],
    "icon": "bar-chart-horizontal",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = lollipop
