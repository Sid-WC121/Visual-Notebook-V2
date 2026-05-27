"""Dynamic viz catalog — discovers chart modules and exposes metadata.

Each module in `visual_notebook.viz/` can register itself by exporting:

    METADATA: dict | VizMetadata
    apply: Callable[[pl.DataFrame, dict], dict]

`METADATA` is the single source of truth. The backend derives `ParamSpec`
entries from it, and the frontend consumes it directly to render slots,
extras, icons, and search/filter keywords.
"""

from __future__ import annotations

import importlib
import pkgutil
from dataclasses import dataclass, field
from typing import Any, Callable

import polars as pl

# ── public metadata types ──────────────────────────────────────────────


@dataclass(frozen=True)
class SlotSpec:
    name: str
    label: str
    accepts: str  # "numeric" | "categorical" | "temporal" | "boolean" | "any"
    multiple: bool = False
    optional: bool = False


@dataclass(frozen=True)
class ExtraSpec:
    name: str
    label: str
    type: str  # "number" | "select" | "text"
    default: Any = None
    options: list[str] | None = None
    min: int | float | None = None
    max: int | float | None = None
    step: int | float | None = None


@dataclass(frozen=True)
class VizMetadata:
    id: str
    label: str
    description: str
    category: str  # e.g. "distribution", "comparison", "relationship", "hierarchy", "flow", "temporal"
    tags: list[str] = field(default_factory=list)
    icon: str = "bar-chart-3"  # lucide-react icon name (kebab-case)
    slots: list[SlotSpec] = field(default_factory=list)
    extras: list[ExtraSpec] = field(default_factory=list)
    supports_filter: bool = False
    filter_hint: str = ""


# ── internal registry ──────────────────────────────────────────────────

_VIZ_REGISTRY: dict[str, tuple[VizMetadata, Callable[[pl.DataFrame, dict], dict]]] = {}


def register(metadata: VizMetadata, apply_fn: Callable[[pl.DataFrame, dict], dict]) -> None:
    """Register a viz module manually (used by auto-discovery)."""
    _VIZ_REGISTRY[metadata.id] = (metadata, apply_fn)


def get_metadata(viz_id: str) -> VizMetadata:
    if viz_id not in _VIZ_REGISTRY:
        raise KeyError(f"Unknown viz: {viz_id!r}")
    return _VIZ_REGISTRY[viz_id][0]


def get_apply(viz_id: str) -> Callable[[pl.DataFrame, dict], dict]:
    if viz_id not in _VIZ_REGISTRY:
        raise KeyError(f"Unknown viz: {viz_id!r}")
    return _VIZ_REGISTRY[viz_id][1]


def list_ids() -> list[str]:
    return list(_VIZ_REGISTRY.keys())


# ── auto-discovery ─────────────────────────────────────────────────────


def discover() -> None:
    """Scan `visual_notebook.viz` for modules exporting `METADATA` + `apply`."""
    import visual_notebook.viz as viz_pkg

    for _, mod_name, is_pkg in pkgutil.iter_modules(viz_pkg.__path__):
        if is_pkg or mod_name.startswith("_") or mod_name == "catalog":
            continue
        full_name = f"visual_notebook.viz.{mod_name}"
        try:
            mod = importlib.import_module(full_name)
        except Exception:
            continue

        metadata_raw = getattr(mod, "METADATA", None)
        apply_fn = getattr(mod, "apply", None)
        if metadata_raw is None or apply_fn is None:
            continue

        if isinstance(metadata_raw, dict):
            metadata = _metadata_from_dict(metadata_raw)
        elif isinstance(metadata_raw, VizMetadata):
            metadata = metadata_raw
        else:
            continue

        register(metadata, apply_fn)


def _metadata_from_dict(d: dict) -> VizMetadata:
    """Build a VizMetadata from a plain dict (convenience)."""
    slots = [SlotSpec(**s) for s in d.get("slots", [])]
    extras = [ExtraSpec(**e) for e in d.get("extras", [])]
    return VizMetadata(
        id=d["id"],
        label=d["label"],
        description=d.get("description", ""),
        category=d.get("category", "other"),
        tags=d.get("tags", []),
        icon=d.get("icon", "bar-chart-3"),
        slots=slots,
        extras=extras,
        supports_filter=d.get("supports_filter", False),
        filter_hint=d.get("filter_hint", ""),
    )


# ── backend helpers ────────────────────────────────────────────────────

def _accepts_to_param_kind(accepts: str, optional: bool = False) -> str:
    """Translate a slot `accepts` value into a backend ParamSpec kind."""
    mapping = {
        "numeric": "column_numeric",
        "categorical": "column_categorical",
        "temporal": "column_temporal",
        "boolean": "column",
        "any": "column",
    }
    kind = mapping.get(accepts, "column")
    if optional and kind.startswith("column_"):
        kind = kind + "_optional"
    elif optional:
        kind = kind + "_optional"
    return kind


def make_param_specs(metadata: VizMetadata) -> list[dict]:
    """Return a list of plain dicts that mirror ParamSpec for the operation registry."""
    params: list[dict] = []
    for slot in metadata.slots:
        params.append(
            {
                "name": slot.name,
                "kind": _accepts_to_param_kind(slot.accepts, slot.optional),
                "label": slot.label,
            }
        )
    for extra in metadata.extras:
        if extra.type == "number":
            params.append(
                {
                    "name": extra.name,
                    "kind": "int",
                    "label": extra.label,
                    "default": extra.default,
                }
            )
        elif extra.type == "select":
            params.append(
                {
                    "name": extra.name,
                    "kind": "enum",
                    "label": extra.label,
                    "options": extra.options or [],
                    "default": extra.default,
                }
            )
        else:
            params.append(
                {
                    "name": extra.name,
                    "kind": "text",
                    "label": extra.label,
                    "default": extra.default,
                }
            )
    return params


# ── frontend-friendly catalog ──────────────────────────────────────────

def catalog() -> list[dict]:
    """Return a list of chart metadata dicts for the frontend."""
    out: list[dict] = []
    for metadata, _ in _VIZ_REGISTRY.values():
        out.append(
            {
                "id": metadata.id,
                "label": metadata.label,
                "description": metadata.description,
                "category": metadata.category,
                "tags": metadata.tags,
                "icon": metadata.icon,
                "slots": [
                    {
                        "name": s.name,
                        "label": s.label,
                        "accepts": s.accepts,
                        "multiple": s.multiple,
                        "optional": s.optional,
                    }
                    for s in metadata.slots
                ],
                "extras": [
                    {
                        "name": e.name,
                        "label": e.label,
                        "type": e.type,
                        "default": e.default,
                        "options": e.options,
                        "min": e.min,
                        "max": e.max,
                        "step": e.step,
                    }
                    for e in metadata.extras
                ],
                "supports_filter": metadata.supports_filter,
                "filter_hint": metadata.filter_hint,
            }
        )
    return out
