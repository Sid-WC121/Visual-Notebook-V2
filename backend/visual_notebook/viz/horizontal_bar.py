"""Simple horizontal bar chart — ECharts `bar` on category y-axis."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    MONO,
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    fmt_count,
    title,
)


def horizontal_bar(df: pl.DataFrame, params: dict) -> dict:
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

    grouped = grouped.head(20)
    cats = grouped.get_column(col).cast(pl.Utf8).to_list()
    vals = grouped.get_column("v").to_list()

    cats = cats[::-1]
    vals = vals[::-1]

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "_column": col,
        "title": title(f"{col}", " · ".join(subtitle_parts)),
        "grid": {**base_grid(has_subtitle=True), "left": 130, "right": 40},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {"type": "value", **axis_name(val_col or "count"), **axis_style()},
        "yAxis": {
            "type": "category",
            "data": cats,
            "axisLabel": {"color": "#0f172a", "fontSize": 11, "fontFamily": MONO, "fontWeight": 500},
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "series": [{
            "type": "bar",
            "data": vals,
            "itemStyle": {"color": INDIGO, "borderRadius": [0, 4, 4, 0]},
            "barCategoryGap": "25%",
            "label": {
                "show": True,
                "position": "right",
                "formatter": "{c}",
                "color": "#334155",
                "fontSize": 10,
                "fontFamily": SANS,
            },
        }],
    }


METADATA = {
    "id": "viz_horizontal_bar",
    "label": "Horizontal Bar",
    "description": "Simple horizontal bars for comparing category values.",
    "category": "comparison",
    "tags": ["bar", "horizontal", "simple", "categories", "comparison"],
    "icon": "bar-chart-horizontal",
    "slots": [
        {"name": "column", "label": "Category", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = horizontal_bar
