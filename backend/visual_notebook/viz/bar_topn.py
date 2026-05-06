"""Bar chart of top-N most frequent values in a categorical column."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    INDIGO,
    axis_style,
    base_grid,
    base_tooltip,
    title,
)


def bar_topn(df: pl.DataFrame, params: dict) -> dict:
    column: str = params["column"]
    n: int = max(1, int(params.get("n", 10)))

    counts = (
        df.group_by(column)
          .agg(pl.len().alias("count"))
          .sort("count", descending=True)
          .head(n)
    )
    cats = counts.get_column(column).cast(pl.Utf8).to_list()
    vals = counts.get_column("count").to_list()

    # Reverse for ECharts horizontal bars (largest at top).
    cats = cats[::-1]
    vals = vals[::-1]

    return {
        "title": title(f"Top {n} · {column}"),
        "grid": {**base_grid(), "left": 120, "right": 32},
        "tooltip": {**base_tooltip(), "trigger": "axis"},
        "xAxis": {"type": "value", "name": "count",
                  "nameTextStyle": {"color": "#c8c8d0", "fontSize": 11},
                  **axis_style()},
        "yAxis": {"type": "category", "data": cats,
                  "axisLabel": {"color": "#e8e8ee", "fontSize": 12,
                                "fontFamily": "ui-monospace, Menlo, monospace"},
                  **{k: v for k, v in axis_style().items() if k != "axisLabel"}},
        "series": [{
            "type": "bar",
            "data": vals,
            "itemStyle": {"color": INDIGO, "borderRadius": [0, 4, 4, 0]},
            "barCategoryGap": "30%",
        }],
    }
