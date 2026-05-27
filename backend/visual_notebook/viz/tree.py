"""Tree chart — ECharts `tree` series showing hierarchical parent-child relationships."""

from __future__ import annotations

import polars as pl

from visual_notebook.viz._common import (
    base_grid,
    base_tooltip,
    maybe_pluralise,
    title,
)


def tree(df: pl.DataFrame, params: dict) -> dict:
    parent_col: str = params["parent"]
    child_col: str = params["child"]
    val_col: str | None = params.get("value")

    cols = [parent_col, child_col]
    if val_col:
        cols.append(val_col)

    sub = df.select(cols).drop_nulls()
    total = len(df)
    plotted = len(sub)
    dropped = total - plotted

    # Build tree structure
    children_map: dict[str, list[dict]] = {}
    root_candidates: set[str] = set()
    all_children: set[str] = set()

    for row in sub.iter_rows(named=True):
        p = str(row[parent_col])
        c = str(row[child_col])
        v = float(row[val_col]) if val_col else 1
        all_children.add(c)
        root_candidates.discard(c)
        if p not in all_children:
            root_candidates.add(p)
        children_map.setdefault(p, []).append({"name": c, "value": v})

    # Find the most frequent root
    roots = [r for r in root_candidates if r in children_map]
    if not roots:
        roots = list(children_map.keys())[:1]
    root_name = roots[0] if roots else "Root"

    tree_data = {
        "name": root_name,
        "children": children_map.get(root_name, []),
    }

    # Attach deeper levels if child is also a parent
    def attach(node: dict):
        if node["name"] in children_map:
            node["children"] = children_map[node["name"]]
            for child in node["children"]:
                attach(child)

    attach(tree_data)

    subtitle_parts = [maybe_pluralise(plotted, "row")]
    if dropped:
        subtitle_parts.append(f"{dropped} dropped (null)")

    return {
        "title": title(f"Tree: {parent_col} → {child_col}", " · ".join(subtitle_parts)),
        "tooltip": base_tooltip(),
        "series": [{
            "type": "tree",
            "data": [tree_data],
            "top": "5%",
            "bottom": "5%",
            "layout": "orthogonal",
            "orient": "LR",
            "symbol": "emptyCircle",
            "symbolSize": 7,
            "initialTreeDepth": 3,
            "label": {
                "position": "left",
                "verticalAlign": "middle",
                "align": "right",
                "fontSize": 11,
            },
            "leaves": {
                "label": {
                    "position": "right",
                    "verticalAlign": "middle",
                    "align": "left",
                }
            },
            "expandAndCollapse": True,
            "animationDuration": 550,
            "animationDurationUpdate": 750,
        }],
    }


METADATA = {
    "id": "viz_tree",
    "label": "Tree",
    "description": "Hierarchical tree diagram showing parent-child relationships.",
    "category": "hierarchy",
    "tags": ["tree", "hierarchy", "parent-child", "branches", "levels"],
    "icon": "git-branch",
    "slots": [
        {"name": "parent", "label": "Parent", "accepts": "categorical"},
        {"name": "child", "label": "Child", "accepts": "categorical"},
        {"name": "value", "label": "Value", "accepts": "numeric", "optional": True},
    ],
}

apply = tree
