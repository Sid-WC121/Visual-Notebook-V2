"""Timeline / line chart over a temporal x-axis."""

from __future__ import annotations

import polars as pl
from bokeh.plotting import figure


def timeline(df: pl.DataFrame, params: dict) -> figure:
    """Line of `params['y']` over `params['x']` (temporal), sorted ascending."""
    x_col: str = params["x"]
    y_col: str = params["y"]

    sub = (
        df.select([x_col, y_col])
        .drop_nulls()
        .sort(x_col)
    )
    xs = sub.get_column(x_col).to_list()
    ys = sub.get_column(y_col).to_list()

    p = figure(
        title=f"{y_col} over {x_col}",
        height=400,
        sizing_mode="stretch_width",
        x_axis_type="datetime",
        x_axis_label=x_col,
        y_axis_label=y_col,
        tools="pan,wheel_zoom,box_zoom,reset,save",
    )
    p.line(xs, ys, line_width=2, line_color="#818cf8")
    p.scatter(xs, ys, size=3, fill_color="#6366f1", line_color=None, alpha=0.5)
    return p
