"""Bubble chart — ECharts `scatter` series with symbolSize mapped to a third column."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO_LIGHT,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)


def bubble(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]
    size_col: str = params["size"]
    scale: float = float(params.get("scale", 1))

    raw = df.select([x_col, y_col, size_col])
    sub = raw.drop_nulls()
    total = len(raw)
    plotted = len(sub)
    dropped = total - plotted

    xs = sub.get_column(x_col).to_list()
    ys = sub.get_column(y_col).to_list()
    sizes = sub.get_column(size_col).to_list()

    mn = min(sizes)
    mx = max(sizes)
    rng = mx - mn if mx != mn else 1

    data = [
        [x, y, s, max(4, min(60, ((s - mn) / rng) * 50 * scale + 6))]
        for x, y, s in zip(xs, ys, sizes)
    ]

    subtitle_parts = [maybe_pluralise(plotted, "bubble")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title(f"{y_col} vs {x_col} (size={size_col})", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": {
            **base_tooltip(),
            "formatter": "{a0}<br/>" + x_col + ": {c[0]}<br/>" + y_col + ": {c[1]}<br/>" + size_col + ": {c[2]}",
        },
        "xAxis": {"type": "value", **axis_name(x_col), **axis_style()},
        "yAxis": {"type": "value", **axis_name(y_col, gap=44), **axis_style()},
        "series": [{
            "type": "scatter",
            "data": data,
            "symbolSize": (d: list) => d[3],
            "itemStyle": {
                "color": INDIGO_LIGHT,
                "opacity": 0.6,
                "borderColor": "#4f46e5",
                "borderWidth": 0.5,
            },
        }],
    }


METADATA = {
    "id": "viz_bubble",
    "label": "Bubble Chart",
    "description": "Scatter plot where point size is proportional to a third numeric column.",
    "category": "relationship",
    "tags": ["bubble", "scatter", "3-variable", "size", "correlation"],
    "icon": "scatter-chart",
    "slots": [
        {"name": "x", "label": "X (numeric)", "accepts": "numeric"},
        {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
        {"name": "size", "label": "Size", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "scale", "label": "Size scale", "type": "number", "default": 1, "min": 0.1, "max": 5, "step": 0.1},
    ],
}

apply = bubble
