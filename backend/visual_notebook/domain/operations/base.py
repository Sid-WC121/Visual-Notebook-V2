"""Base dataclasses for the operations registry.

`ParamSpec` describes one parameter of an operation (used by the frontend
to auto-render a form).  `Operation` bundles the metadata (id, label,
menu, kind), the executable callback, and an optional `describe`
callback used to produce a human-readable summary for the lineage trail.

The `describe` field lets each operation co-locate its own pretty-print
logic instead of forcing one giant if/elif in a central
`format_description`.  Keeps the Open/Closed principle: adding a new op
doesn't require editing a shared dispatcher.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class ParamSpec:
    name: str
    kind: str
    label: str
    options: list[str] | None = None
    default: Any = None
    depends_on: str | None = None


@dataclass(frozen=True)
class Operation:
    """An entry in the registry.

    Op kinds:
      - "data" → `(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame`
      - "viz"  → `(df: pl.DataFrame, params: dict) -> dict`     (ECharts option / Leaflet payload)
      - "view" → `(lf: pl.LazyFrame, params: dict) -> dict`     (read-only inspection)
    """

    id: str
    label: str
    menu: str
    kind: str
    params: list[ParamSpec]
    apply: Callable[..., Any]
    # Optional per-op describer: `describe(params) -> str`.
    # When None the registry falls back to `op.label`.
    describe: Callable[[dict], str] | None = None
