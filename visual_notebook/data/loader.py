"""File loaders. Always return a `pl.LazyFrame` — collection is deferred."""

from __future__ import annotations

import io
from pathlib import Path

import polars as pl


def load_csv(
    path: str | Path,
    *,
    try_parse_dates: bool = True,
    infer_schema_length: int = 10_000,
) -> pl.LazyFrame:
    """Scan a CSV from disk into a `LazyFrame`."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")
    return pl.scan_csv(
        path,
        try_parse_dates=try_parse_dates,
        infer_schema_length=infer_schema_length,
    )


def load_parquet(path: str | Path) -> pl.LazyFrame:
    """Scan a Parquet file from disk into a `LazyFrame`."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Parquet not found: {path}")
    return pl.scan_parquet(path)


def load_csv_from_bytes(
    content: bytes,
    *,
    separator: str = ",",
    try_parse_dates: bool = True,
    infer_schema_length: int = 10_000,
) -> pl.LazyFrame:
    """Read CSV bytes (e.g. from a browser upload) into a `LazyFrame`.

    `pl.read_csv` is used (not `scan_csv`) because the source is an
    in-memory buffer; the returned DataFrame is wrapped via `.lazy()` so
    downstream operations still defer.
    """
    df = pl.read_csv(
        io.BytesIO(content),
        separator=separator,
        try_parse_dates=try_parse_dates,
        infer_schema_length=infer_schema_length,
    )
    return df.lazy()


def load_parquet_from_bytes(content: bytes) -> pl.LazyFrame:
    """Read Parquet bytes into a `LazyFrame`."""
    return pl.read_parquet(io.BytesIO(content)).lazy()


def load_from_upload(filename: str, content: bytes) -> pl.LazyFrame:
    """Dispatch on filename extension. Used by the upload panel."""
    name = filename.lower()
    if name.endswith(".csv"):
        return load_csv_from_bytes(content, separator=",")
    if name.endswith(".tsv"):
        return load_csv_from_bytes(content, separator="\t")
    if name.endswith(".parquet"):
        return load_parquet_from_bytes(content)
    raise ValueError(
        f"Unsupported file type: {filename!r} (expected .csv, .tsv, or .parquet)"
    )
