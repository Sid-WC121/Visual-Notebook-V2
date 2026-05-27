"""Histogram — ECharts `bar` series with manually computed bins."""

from __future__ import annotations

import numpy as np
import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    SANS,
    axis_name,
    axis_style,
    base_grid,
    base_tooltip,
    fmt_count,
    fmt_num,
    maybe_pluralise,
    title,
)


def histogram(df: pl.DataFrame, params: dict) -> dict:
    column: str = params["column"]
    bins: int = max(2, int(params.get("bins", 30)))

    raw = df.get_column(column)
    nulls = int(raw.null_count())
    values = raw.drop_nulls().to_numpy()
    # Polars `null` ≠ float NaN — `drop_nulls()` removes the former but
    # NaN survives. `np.histogram` then crashes with "autodetected range
    # of [nan, nan] is not finite". Strip them manually.
    if values.dtype.kind == "f":
        values = values[~np.isnan(values)]
    if values.size == 0:
        return _empty(f"Histogram of {column}", "no values")

    counts, edges = np.histogram(values, bins=bins)
    # Short axis labels = lower edge of each bin only ("1.0", "1.8", "2.6",
    # …). The full range stays in the tooltip via `_binEdges` so the user
    # can still read "1.0 – 1.8" on hover. Long "X – Y" labels here made
    # axes unreadable on narrow chart widths.
    labels = [fmt_num(edges[i]) for i in range(bins)]
    # Full ranges, used by the frontend's tooltip formatter (see
    # `buildInteractiveSpec` in utils/charts.ts).
    bin_ranges = [
        f"{fmt_num(edges[i])} – {fmt_num(edges[i + 1])}" for i in range(bins)
    ]

    subtitle_parts = [
        f"{bins} bins",
        maybe_pluralise(int(values.size), "value"),
    ]
    if nulls:
        subtitle_parts.append(f"{fmt_count(nulls)} null{'' if nulls == 1 else 's'}")

    return {
        "title": title(f"Histogram of {column}", " · ".join(subtitle_parts)),
        "grid": base_grid(has_subtitle=True),
        # Tooltip shows the full bin range ("1.0 – 1.8") even though the
        # axis label is just the lower edge — fmt by index.
        "tooltip": {
            **base_tooltip(),
            "trigger": "axis",
            "axisPointer": {"type": "shadow"},
        },
        "xAxis": {
            "type": "category",
            "data": labels,
            **axis_name(column, gap=44),
            "axisLabel": {
                # Short numeric labels ("1.0", "1.8", ...) don't normally
                # overlap; rotate slightly so they still feel like a number
                # line. `hideOverlap` is the safety net if the user picks
                # a very high bin count on a narrow chart.
                "interval": "auto",
                "hideOverlap": True,
                "rotate": 0,
                "color": "#64748b",
                "fontSize": 10,
                "fontFamily": SANS,
                "margin": 10,
            },
            **{k: v for k, v in axis_style().items() if k != "axisLabel"},
        },
        "yAxis": {
            "type": "value",
            **axis_name("count"),
            **axis_style(),
        },
        "series": [{
            "type": "bar",
            "data": counts.tolist(),
            "itemStyle": {"color": INDIGO, "borderRadius": [4, 4, 0, 0]},
            "barCategoryGap": "12%",
        }],
        "_binEdges": edges.tolist(),
        "_binRanges": bin_ranges,
        "_column": column,
    }


def _empty(title_text: str, subtitle: str) -> dict:
    return {
        "title": title(title_text, subtitle),
        "graphic": [{
            "type": "text",
            "left": "center", "top": "middle",
            "style": {
                "text": "no data",
                "fill": "#94a3b8",
                "font": "12px ui-monospace, Menlo, monospace",
            },
        }],
    }


METADATA = {
    "id": "viz_histogram",
    "label": "Histogram",
    "description": "Shows the frequency distribution of a single numeric column.",
    "category": "distribution",
    "tags": ["histogram", "distribution", "frequency", "bins", "numeric"],
    "icon": "bar-chart-3",
    "slots": [
        {"name": "column", "label": "Numeric column", "accepts": "numeric"},
    ],
    "extras": [
        {"name": "bins", "label": "Bins", "type": "number", "default": 30, "min": 2, "max": 200},
    ],
    "supports_filter": True,
    "filter_hint": "Click on a bar to filter by that bin.",
}

apply = histogram
