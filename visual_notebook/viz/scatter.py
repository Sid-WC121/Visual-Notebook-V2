"""Scatter plot."""

from __future__ import annotations

import polars as pl
from bokeh.plotting import figure


def scatter(df: pl.DataFrame, params: dict) -> figure:
    """Render `params['y']` vs `params['x']` as a scatter."""
    x_col: str = params["x"]
    y_col: str = params["y"]

    sub = df.select([x_col, y_col]).drop_nulls()
    xs = sub.get_column(x_col).to_list()
    ys = sub.get_column(y_col).to_list()

    p = figure(
        title=f"{y_col} vs {x_col}",
        height=400,
        sizing_mode="stretch_width",
        x_axis_label=x_col,
        y_axis_label=y_col,
        tools="pan,wheel_zoom,box_zoom,reset,save",
    )
    p.scatter(xs, ys, size=5, fill_color="#6366f1", line_color=None, alpha=0.6)
    return p
