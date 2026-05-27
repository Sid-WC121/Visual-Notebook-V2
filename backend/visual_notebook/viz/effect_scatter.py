"""Effect scatter — ECharts `effectScatter` with animated ripple."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)


def effect_scatter(df: pl.DataFrame, params: dict) -> dict:
    x_col: str = params["x"]
    y_col: str = params["y"]

    raw = df.select([x_col, y_col])
    sub = raw.drop_nulls()
    total = len(raw)
    plotted = len(sub)
    dropped = total - plotted

    points = list(zip(
        sub.get_column(x_col).to_list(),
        sub.get_column(y_col).to_list(),
    ))

    subtitle_parts = [maybe_pluralise(plotted, "point")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title(f"{y_col} vs {x_col}", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        "tooltip": base_tooltip(),
        "xAxis": {"type": "value", **axis_name(x_col), **axis_style()},
        "yAxis": {"type": "value", **axis_name(y_col, gap=44), **axis_style()},
        "series": [{
            "type": "effectScatter",
            "data": points,
            "symbolSize": 10,
            "rippleEffect": {"brushType": "stroke", "scale": 3},
            "itemStyle": {
                "color": "#6366f1",
                "opacity": 0.7,
                "borderColor": "#4f46e5",
                "borderWidth": 1,
            },
        }],
    }


METADATA = {
    "id": "viz_effect_scatter",
    "label": "Effect Scatter",
    "description": "Animated scatter with ripple effects on each data point.",
    "category": "relationship",
    "tags": ["effect", "scatter", "ripple", "animated", "correlation"],
    "icon": "scatter-chart",
    "slots": [
        {"name": "x", "label": "X (numeric)", "accepts": "numeric"},
        {"name": "y", "label": "Y (numeric)", "accepts": "numeric"},
    ],
}

apply = effect_scatter
