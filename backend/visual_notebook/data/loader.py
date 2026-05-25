"""File loaders. Always return a prepared `pl.LazyFrame`."""

from __future__ import annotations

import io
from pathlib import Path

import polars as pl


TEXT_EDGE_NOISE = "\ufeff\ufffd\u0096\u2013\u2014\u2212 \t\r\n"
DATETIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y",
)


def load_csv_from_bytes(
    content: bytes,
    *,
    separator: str = ",",
    try_parse_dates: bool = False,
    infer_schema_length: int = 10_000,
) -> pl.LazyFrame:
    """Read CSV bytes into a `LazyFrame` (via in-memory `read_csv`)."""
    df = pl.read_csv(
        io.BytesIO(content),
        separator=separator,
        try_parse_dates=try_parse_dates,
        infer_schema_length=infer_schema_length,
        encoding="utf8-lossy",
    )
    return auto_prepare(df.lazy())


def load_csv_from_path(
    path: str | Path,
    *,
    separator: str = ",",
    try_parse_dates: bool = False,
    infer_schema_length: int = 10_000,
) -> pl.LazyFrame:
    """Scan a CSV path lazily so large uploads do not need to live in memory."""
    lf = pl.scan_csv(
        str(path),
        separator=separator,
        try_parse_dates=try_parse_dates,
        infer_schema_length=infer_schema_length,
        encoding="utf8-lossy",
    )
    return auto_prepare(lf)


def load_parquet_from_bytes(content: bytes) -> pl.LazyFrame:
    return auto_prepare(pl.read_parquet(io.BytesIO(content)).lazy())


def load_parquet_from_path(path: str | Path) -> pl.LazyFrame:
    return auto_prepare(pl.scan_parquet(str(path)))


def load_from_upload(filename: str, content: bytes) -> pl.LazyFrame:
    """Dispatch on filename extension."""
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


def load_from_path(filename: str, path: str | Path) -> pl.LazyFrame:
    """Dispatch on filename extension for an already stored upload."""
    name = filename.lower()
    if name.endswith(".csv"):
        return load_csv_from_path(path, separator=",")
    if name.endswith(".tsv"):
        return load_csv_from_path(path, separator="\t")
    if name.endswith(".parquet"):
        return load_parquet_from_path(path)
    raise ValueError(
        f"Unsupported file type: {filename!r} (expected .csv, .tsv, or .parquet)"
    )


def auto_prepare(lf: pl.LazyFrame) -> pl.LazyFrame:
    """Apply quiet, user-invisible type cleanup.

    The UI intentionally does not ask users to cast or parse columns. We sample
    string columns and promote obvious dates/numbers while keeping ambiguous
    categorical strings unchanged.
    """
    schema = lf.collect_schema()
    text_cols = [name for name, dtype in schema.items() if dtype == pl.Utf8]
    if not text_cols:
        return lf

    cleaned = lf.with_columns(
        pl.col(c).str.strip_chars(TEXT_EDGE_NOISE).alias(c) for c in text_cols
    )

    try:
        sample = cleaned.select(text_cols).head(1000).collect()
    except Exception:  # noqa: BLE001
        return cleaned

    conversions: list[pl.Expr] = []
    for col in text_cols:
        series = sample.get_column(col).drop_nulls()
        if series.is_empty():
            continue

        non_null = len(series)
        numeric = series.cast(pl.Float64, strict=False).drop_nulls()
        numeric_ratio = len(numeric) / non_null
        if numeric_ratio >= 0.95:
            int_values = series.cast(pl.Int64, strict=False).drop_nulls()
            if len(int_values) == len(numeric):
                conversions.append(pl.col(col).cast(pl.Int64, strict=False).alias(col))
            else:
                conversions.append(pl.col(col).cast(pl.Float64, strict=False).alias(col))
            continue

        for fmt in DATETIME_FORMATS:
            parsed = series.str.strptime(pl.Datetime, fmt, strict=False).drop_nulls()
            if len(parsed) / non_null >= 0.95:
                conversions.append(
                    pl.col(col).str.strptime(pl.Datetime, fmt, strict=False).alias(col)
                )
                break

    if conversions:
        return cleaned.with_columns(conversions)
    return cleaned
