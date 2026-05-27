"""Chart registry — dynamically built from the viz catalog.

Each entry delegates the actual rendering to a module in
`visual_notebook/viz/`. Adding a new chart only requires dropping a
new .py file with `METADATA` + `apply` in that package.
"""

from __future__ import annotations

from visual_notebook.viz.catalog import (
    discover as _discover_viz,
    list_ids as _viz_ids,
    get_metadata as _viz_meta,
    get_apply as _viz_apply,
    make_param_specs,
)
from ..base import Operation, ParamSpec


def _build_viz_ops() -> list[Operation]:
    """Dynamically build Operation objects from discovered viz modules."""
    _discover_viz()
    ops: list[Operation] = []
    for viz_id in _viz_ids():
        meta = _viz_meta(viz_id)
        apply_fn = _viz_apply(viz_id)
        params = [ParamSpec(**p) for p in make_param_specs(meta)]
        ops.append(
            Operation(
                id=meta.id,
                label=meta.label,
                menu="Visualize",
                kind="viz",
                params=params,
                apply=apply_fn,
            )
        )
    return ops


OPS: list[Operation] = _build_viz_ops()
