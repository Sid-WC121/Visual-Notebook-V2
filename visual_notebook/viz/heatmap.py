"""2-D categorical heatmap (count of rows per (x, y) pair)."""

from __future__ import annotations

import polars as pl
from bokeh.models import ColorBar, FactorRange, LinearColorMapper
from bokeh.plotting import figure


def heatmap(df: pl.DataFrame, params: dict) -> figure:
    """Render a count heatmap of two categorical columns."""
    x_col: str = params["x"]
    y_col: str = params["y"]

    grouped = (
        df.group_by([x_col, y_col])
        .agg(pl.len().alias("__count__"))
    )
    xs = [str(v) for v in grouped.get_column(x_col).to_list()]
    ys = [str(v) for v in grouped.get_column(y_col).to_list()]
    counts = grouped.get_column("__count__").to_list()

    x_factors = sorted(set(xs))
    y_factors = sorted(set(ys))

    palette = (
        "#1e1b4b", "#312e81", "#3730a3", "#4338ca",
        "#4f46e5", "#6366f1", "#818cf8", "#a5b4fc",
    )
    mapper = LinearColorMapper(palette=palette, low=min(counts), high=max(counts))

    p = figure(
        title=f"Heatmap — {x_col} × {y_col}",
        height=400,
        sizing_mode="stretch_width",
        x_range=FactorRange(*x_factors),
        y_range=FactorRange(*y_factors),
        tools="hover,save",
        tooltips=[(x_col, "@x"), (y_col, "@y"), ("count", "@count")],
    )
    p.rect(
        x=xs,
        y=ys,
        width=1.0,
        height=1.0,
        source={"x": xs, "y": ys, "count": counts},
        fill_color={"field": "count", "transform": mapper},
        line_color=None,
    )
    p.add_layout(ColorBar(color_mapper=mapper, label_standoff=8), "right")
    p.xaxis.major_label_orientation = 0.7
    return p
