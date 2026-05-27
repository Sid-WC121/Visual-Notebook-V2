"""Pictorial bar — ECharts `pictorialBar` using built-in symbols."""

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


def pictorial_bar(df: pl.DataFrame, params: dict) -> dict:
    col: str = params["column"]
    val_col: str | None = params.get("value")
    symbol: str = params.get("symbol", "pin")

    cols = [col]
    if val_col:
        cols.append(val_col)

    sub = df.select(cols).drop_nulls()
    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    if val_col:
        grouped = sub.group_by(col).agg(pl.col(val_col).sum().alias("v")).sort("v", descending=True).head(15)
    else:
        grouped = sub.group_by(col).len(name="v").sort("v", descending=True).head(15)

    categories = grouped.get_column(col).cast(pl.Utf8).to_list()
    values = grouped.get_column("v").to_list()

    # Reverse for horizontal
    categories = categories[::-1]
    values = values[::-1]

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"Pictorial: {col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "left": 120},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {"type": "value", **axis_name("value"), **axis_style()},
        "yAxis": {
            "type": "category",
            "data": categories,
            "axisLabel": {"color": "#334155", "fontSize": 11, "fontFamily": SANS, "fontWeight": 500},
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "series": [{
            "type": "pictorialBar",
            "symbol": symbol,
            "symbolRepeat": "fixed",
            "symbolMargin": "5%",
            "symbolClip": True,
            "symbolSize": [20, 20],
            "symbolBoundingData": max(values) if values else 1,
            "data": values,
            "itemStyle": {"color": INDIGO},
            "z": 10,
        }, {
            "type": "pictorialBar",
            "itemStyle": {"opacity": 0.15},
            "label": {"show": True, "position": "right", "offset": [10, 0], "fontSize": 11, "fontFamily": SANS},
            "symbol": symbol,
            "symbolRepeat": "fixed",
            "symbolMargin": "5%",
            "symbolSize": [20, 20],
            "symbolBoundingData": max(values) if values else 1,
            "data": values,
            "z": 5,
        }],
    }


METADATA = {
    "id": "viz_pictorial_bar",
    "label": "Pictorial Bar",
    "description": "Horizontal bars built from repeating icons or shapes.",
    "category": "comparison",
    "tags": ["pictorial", "icon", "shapes", "horizontal", "visual"],
    "icon": "bar-chart-horizontal",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
    "extras": [
        {"name": "symbol", "label": "Symbol", "type": "select", "default": "pin", "options": ["pin", "rect", "roundRect", "triangle", "diamond", "arrow", "path://M0,10 L10,10 C5.5,10 5.5,5 5,0 C4.5,5 4.5,10 0,10 z"]},
    ],
}

apply = pictorial_bar
