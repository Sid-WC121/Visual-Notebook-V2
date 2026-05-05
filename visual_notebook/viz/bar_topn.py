"""Top-N bar chart for a categorical column."""

from __future__ import annotations

import polars as pl
from bokeh.models import FactorRange
from bokeh.plotting import figure


def bar_topn(df: pl.DataFrame, params: dict) -> figure:
    """Render the top-N most frequent values of a categorical column."""
    column: str = params["column"]
    n: int = int(params.get("n", 10))

    counts = (
        df.group_by(column)
        .agg(pl.len().alias("__count__"))
        .sort("__count__", descending=True)
        .head(n)
    )
    categories = [str(v) for v in counts.get_column(column).to_list()]
    values = counts.get_column("__count__").to_list()

    p = figure(
        title=f"Top {n} — {column}",
        height=400,
        sizing_mode="stretch_width",
        x_range=FactorRange(*categories),
        y_axis_label="count",
        tools="pan,wheel_zoom,box_zoom,reset,save",
    )
    p.vbar(
        x=categories,
        top=values,
        width=0.7,
        fill_color="#6366f1",
        line_color=None,
    )
    p.xaxis.major_label_orientation = 0.7
    return p
