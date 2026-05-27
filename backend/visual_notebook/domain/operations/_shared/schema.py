"""Schema-level helpers: column existence + name validation."""

from __future__ import annotations

import polars as pl


def require_column(schema: pl.Schema, column: str, label: str = "Column") -> None:
    if column not in schema:
        raise ValueError(f"{label} not found: {column!r}")


def new_column_name(schema: pl.Schema, p: dict, default: str) -> str:
    name = (p.get("new_name") or default).strip()
    if not name:
        raise ValueError("New field name cannot be empty.")
    if name in schema:
        raise ValueError(f"Field {name!r} already exists. Pick another name.")
    return name
