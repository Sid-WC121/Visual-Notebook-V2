"""Data layer — Polars-only. Loads files and infers schema metadata.

This layer must not import from `domain`, `viz`, `ui`, or `controller`.
"""

from visual_notebook.data.loader import (
    load_csv,
    load_csv_from_bytes,
    load_from_upload,
    load_parquet,
    load_parquet_from_bytes,
)
from visual_notebook.data.schema import column_stats, infer_schema
from visual_notebook.data.types import ColumnType

__all__ = [
    "ColumnType",
    "column_stats",
    "infer_schema",
    "load_csv",
    "load_csv_from_bytes",
    "load_from_upload",
    "load_parquet",
    "load_parquet_from_bytes",
]
