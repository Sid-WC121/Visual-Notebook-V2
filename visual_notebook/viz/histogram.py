"""Histogram chart.

Pure function: `(df: pl.DataFrame, params: dict) -> bokeh.plotting.figure`.
Knows nothing about the History or Controller.
"""

from __future__ import annotations

import numpy as np
import polars as pl
from bokeh.plotting import figure


def histogram(df: pl.DataFrame, params: dict) -> figure:
    """Render a histogram of `params["column"]` with `params["bins"]` bins."""
    column: str = params["column"]
    bins: int = int(params.get("bins", 30))

    values = df.get_column(column).drop_nulls().to_numpy()

    p = figure(
        title=f"Histogram of {column}",
        height=400,
        sizing_mode="stretch_width",
        x_axis_label=column,
        y_axis_label="count",
    )

    if values.size == 0:
        p.title.text = f"Histogram of {column} (no data)"
        return p

    counts, edges = np.histogram(values, bins=bins)
    p.quad(
        top=counts,
        bottom=0,
        left=edges[:-1],
        right=edges[1:],
        fill_color="#4a90e2",
        line_color="white",
    )
    return p
