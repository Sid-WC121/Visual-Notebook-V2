"""Operations package — public API for the rest of the backend.

Sub-packages by macro-category. Each one exposes an `OPS` list that we
concatenate here into the master `OPERATIONS`. To add a new operation:

  1. Drop a function + Operation entry in the right sub-module.
  2. If it's a brand-new macro, create a sub-package with an `__init__`
     that exposes `OPS`, and add it to the assembly below.

The order in `OPERATIONS` is the order shown in the UI menu, so the
list order in each sub-package matters.
"""

from __future__ import annotations

from dataclasses import asdict

from .aggregate import OPS as AGGREGATE_OPS
from .base import Operation, ParamSpec
from .combine import OPS as COMBINE_OPS
from .filter import OPS as FILTER_OPS
from .transform import OPS as TRANSFORM_OPS
from .view import OPS as VIEW_OPS
from .visualize import OPS as VISUALIZE_OPS


# Menu order: data → filter → join → group/reshape → stats/window → viz → view.
# `TRANSFORM_OPS` already encodes the right order inside (Data, Text,
# DateTime, Arithmetic, Derive).  `AGGREGATE_OPS` follows similar order
# (Group, Reshape, Stats, Window).
OPERATIONS: list[Operation] = [
    *TRANSFORM_OPS,
    *FILTER_OPS,
    *COMBINE_OPS,
    *AGGREGATE_OPS,
    *VISUALIZE_OPS,
    *VIEW_OPS,
]


def get_operation(op_id: str) -> Operation:
    for op in OPERATIONS:
        if op.id == op_id:
            return op
    raise KeyError(f"Unknown operation: {op_id!r}")


def operations_catalog() -> list[dict]:
    """Serialise the registry for the API. The frontend builds menus /
    dialogs from this payload, so the format is the contract."""
    out: list[dict] = []
    for op in OPERATIONS:
        out.append({
            "id": op.id,
            "label": op.label,
            "menu": op.menu,
            "kind": op.kind,
            "params": [asdict(p) for p in op.params],
        })
    return out


def format_description(op: Operation, params: dict) -> str:
    """Human-readable summary for the lineage trail / state description.

    Each `Operation` carries its own `describe` callback; we fall back
    to `op.label` for those that haven't customised it (typically the
    pure viz / view ops).
    """
    return op.describe(params) if op.describe else op.label


__all__ = [
    "OPERATIONS",
    "Operation",
    "ParamSpec",
    "format_description",
    "get_operation",
    "operations_catalog",
]
