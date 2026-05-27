"""Correlation matrix — pairwise Pearson correlation of numeric columns.

Rendered as a symmetric heatmap with diverging colour scale (red = -1,
white = 0, blue = +1) and numeric labels in each cell.
"""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import SANS, axis_name, base_grid, base_tooltip, title

# Diverging palette: red → white → indigo
corr_colors = ["#ef4444", "#f87171", "#fca5a5", "#fecaca",
               "#ffffff",
               "#c7d2fe", "#a5b4fc", "#818cf8", "#4f46e5"]


def correlation(df: pl.DataFrame, params: dict) -> dict:
    cols = params.get("columns") or []
    if cols:
        # Verify all requested columns exist and are numeric
        for c in cols:
            if c not in df.columns:
                raise KeyError(f"Column not found: {c!r}")
            if not df.get_column(c).dtype.is_numeric():
                raise TypeError(f"Column {c!r} is not numeric")
        sub = df.select(cols)
    else:
        # Auto-select all numeric columns
        sub = df.select([
            c for c, dtype in df.schema.items() if dtype.is_numeric()
        ])

    n_cols = len(sub.columns)
    if n_cols < 2:
        raise ValueError("Need at least 2 numeric columns for a correlation matrix.")

    # Compute Pearson correlation matrix
    corr = sub.to_pandas().corr(method="pearson")

    labels = list(corr.columns)
    data: list[list] = []

    for i in range(n_cols):
        for j in range(n_cols):
            v = float(corr.iloc[i, j])
            data.append([j, i, round(v, 2)])

    subtitle = f"{n_cols} numeric columns · Pearson"

    return {
        "title": title("Correlation Matrix", subtitle),
        "grid": {**base_grid(has_subtitle=True), "left": 120, "right": 90, "bottom": 80},
        "tooltip": {
            **base_tooltip(),
            "position": "top",
            "formatter": "{b} × {a}<br/>correlation: <strong>{c}</strong>",
        },
        "xAxis": {
            "type": "category",
            "data": labels,
            **axis_name("", gap=50),
            "position": "top",
            "axisLabel": {
                "interval": 0,
                "rotate": 45,
                "color": "#334155",
                "fontSize": 10,
                "fontFamily": SANS,
                "fontWeight": 500,
            },
            "splitArea": {"show": True},
        },
        "yAxis": {
            "type": "category",
            "data": labels[::-1],
            **axis_name("", gap=120),
            "axisLabel": {
                "interval": 0,
                "color": "#334155",
                "fontSize": 10,
                "fontFamily": SANS,
                "fontWeight": 500,
            },
            "splitArea": {"show": True},
        },
        "visualMap": {
            "min": -1,
            "max": 1,
            "calculable": True,
            "orient": "vertical",
            "right": 8,
            "top": "center",
            "inRange": {"color": corr_colors},
            "textStyle": {"color": "#334155", "fontSize": 11, "fontFamily": SANS},
        },
        "series": [{
            "type": "heatmap",
            "data": data,
            "label": {
                "show": True,
                "formatter": "{@[2]}",
                "color": "#0f172a",
                "fontSize": 11,
                "fontFamily": SANS,
                "fontWeight": 500,
            },
            "itemStyle": {"borderColor": "#ffffff", "borderWidth": 1},
            "emphasis": {
                "itemStyle": {
                    "shadowBlur": 8,
                    "shadowColor": "rgba(79,70,229,0.35)",
                },
            },
        }],
    }


METADATA = {
    "id": "viz_correlation",
    "label": "Correlation Matrix",
    "description": "Heatmap of pairwise Pearson correlations between numeric columns.",
    "category": "relationship",
    "tags": ["correlation", "pearson", "matrix", "heatmap", "numeric", "stats"],
    "icon": "grid-3x3",
    "slots": [
        {"name": "columns", "label": "Columns (optional — leave empty for all numeric)", "accepts": "numeric", "optional": True},
    ],
}

apply = correlation
