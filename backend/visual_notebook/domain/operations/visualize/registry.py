"""Chart registry — just registers the viz_* ops.

Each entry delegates the actual rendering to a small module in
`visual_notebook/viz/`, so this file only describes parameters and
binds the callable. Adding a new chart = add its module under `viz/`
and append one Operation here.
"""

from __future__ import annotations

from visual_notebook.viz.area import area
from visual_notebook.viz.bar_stacked import bar_stacked
from visual_notebook.viz.bar_topn import bar_topn
from visual_notebook.viz.box import boxplot
from visual_notebook.viz.funnel import funnel
from visual_notebook.viz.heatmap import heatmap
from visual_notebook.viz.histogram import histogram
from visual_notebook.viz.map import map_payload
from visual_notebook.viz.pie import pie
from visual_notebook.viz.scatter import scatter
from visual_notebook.viz.timeline import timeline
from visual_notebook.viz.treemap import treemap

from ..base import Operation, ParamSpec


OPS: list[Operation] = [
    Operation(
        "viz_histogram", "Histogram", "Visualize", "viz",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("bins", "int", "Bins", default=30),
        ],
        histogram,
    ),
    Operation(
        "viz_scatter", "Scatter", "Visualize", "viz",
        [
            ParamSpec("x", "column_numeric", "X"),
            ParamSpec("y", "column_numeric", "Y"),
        ],
        scatter,
    ),
    Operation(
        "viz_timeline", "Timeline (line)", "Visualize", "viz",
        [
            ParamSpec("x", "column_temporal", "X (time)"),
            ParamSpec("y", "column_numeric", "Y"),
        ],
        timeline,
    ),
    Operation(
        "viz_area", "Area Chart", "Visualize", "viz",
        [
            ParamSpec("x", "column_temporal", "X (time)"),
            ParamSpec("y", "column_numeric", "Y"),
        ],
        area,
    ),
    Operation(
        "viz_pie", "Pie Chart", "Visualize", "viz",
        [
            ParamSpec("column", "column_categorical", "Column"),
            ParamSpec("n", "int", "Top N", default=5),
        ],
        pie,
    ),
    Operation(
        "viz_funnel", "Funnel Chart", "Visualize", "viz",
        [
            ParamSpec("column", "column_categorical", "Column"),
            ParamSpec("n", "int", "Top N", default=5),
        ],
        funnel,
    ),
    Operation(
        "viz_treemap", "Treemap", "Visualize", "viz",
        [
            ParamSpec("column", "column_categorical", "Category"),
            ParamSpec("value", "column_numeric", "Value"),
        ],
        treemap,
    ),
    Operation(
        "viz_bar_stacked", "Stacked Bar", "Visualize", "viz",
        [
            ParamSpec("x", "column", "X Axis"),
            ParamSpec("by", "column_categorical", "Stack By"),
            ParamSpec("y", "column_numeric", "Y Value"),
        ],
        bar_stacked,
    ),
    Operation(
        "viz_boxplot", "Box Plot", "Visualize", "viz",
        [
            ParamSpec("column", "column_numeric", "Column"),
            ParamSpec("by", "column_categorical", "Group by"),
        ],
        boxplot,
    ),
    Operation(
        "viz_bar_topn", "Bar (top N)", "Visualize", "viz",
        [
            ParamSpec("column", "column_categorical", "Column"),
            ParamSpec("n", "int", "N", default=10),
        ],
        bar_topn,
    ),
    Operation(
        "viz_heatmap", "Heatmap", "Visualize", "viz",
        [
            ParamSpec("x", "column", "X (any)"),
            ParamSpec("y", "column", "Y (any)"),
            ParamSpec("value", "column_numeric_optional", "Value (optional)"),
            ParamSpec(
                "agg", "enum", "Aggregation",
                options=["count", "mean", "sum", "min", "max"], default="count",
            ),
            ParamSpec("bins", "int", "Bins (numeric / temporal axes)", default=10),
        ],
        heatmap,
    ),
    Operation(
        "viz_map", "Map (lat / lon)", "Visualize", "viz",
        [
            ParamSpec("lat", "column_geo_lat", "Latitude (geo-tagged)"),
            ParamSpec("lon", "column_geo_lon", "Longitude (geo-tagged)"),
        ],
        map_payload,
    ),
]
