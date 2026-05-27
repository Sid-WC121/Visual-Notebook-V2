"""DateTime macro-category ops: extract parts, floor, diff, offset.

Each op writes a single new column from one or two temporal inputs.
"""

from __future__ import annotations

import polars as pl

from .._shared import new_column_name, require_column
from ..base import Operation, ParamSpec
from .text import str_target_name


# ---------- Extract part (year/month/day/...) ----------


def _derive_datetime_part(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    dtype = schema[col]
    if not dtype.is_temporal():
        raise ValueError("Pick a date/time field.")
    part = p["part"]
    out = new_column_name(schema, p, f"{col}_{part}")
    exprs = {
        "year": pl.col(col).dt.year(),
        "month": pl.col(col).dt.month(),
        "day": pl.col(col).dt.day(),
        "hour": pl.col(col).dt.hour(),
        "weekday": pl.col(col).dt.weekday(),
        "date": pl.col(col).dt.date(),
    }
    if part not in exprs:
        raise ValueError(f"Unknown date/time part: {part!r}")
    return lf.with_columns(exprs[part].alias(out))


# ---------- Floor to unit ----------


_DATE_TRUNCATE_MAP = {
    "minute": "1m",
    "hour": "1h",
    "day": "1d",
    "week": "1w",
    "month": "1mo",
    "quarter": "1q",
    "year": "1y",
}


def _date_floor(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_temporal():
        raise ValueError("Pick a date/time field.")
    unit = (p.get("unit") or "day").strip()
    if unit not in _DATE_TRUNCATE_MAP:
        raise ValueError(f"Unknown unit: {unit!r}")
    interval = _DATE_TRUNCATE_MAP[unit]
    out = str_target_name(schema, p, col, f"floor_{unit}")
    return lf.with_columns(pl.col(col).dt.truncate(interval).alias(out))


# ---------- Difference between two dates ----------


def _date_diff(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    left = p["left"]
    right = p["right"]
    require_column(schema, left, "First field")
    require_column(schema, right, "Second field")
    if not (schema[left].is_temporal() and schema[right].is_temporal()):
        raise ValueError("Date diff needs two date/time fields.")
    unit = (p.get("unit") or "days").strip()
    out = new_column_name(schema, p, f"{left}_minus_{right}")
    seconds = (pl.col(left) - pl.col(right)).dt.total_seconds()
    divisors = {"seconds": 1, "minutes": 60, "hours": 3600, "days": 86400}
    if unit not in divisors:
        raise ValueError(f"Unknown duration unit: {unit!r}")
    expr = seconds / divisors[unit] if divisors[unit] != 1 else seconds
    return lf.with_columns(expr.alias(out))


# ---------- Offset (add/subtract units) ----------


_DATE_OFFSET_SUFFIX = {"days": "d", "weeks": "w", "months": "mo", "years": "y"}


def _date_offset(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_temporal():
        raise ValueError("Pick a date/time field.")
    amount_raw = p.get("amount", 1)
    try:
        amount = int(amount_raw)
    except (TypeError, ValueError):
        raise ValueError("Amount must be an integer.")
    unit = (p.get("unit") or "days").strip()
    suffix = _DATE_OFFSET_SUFFIX.get(unit)
    if suffix is None:
        raise ValueError(f"Unknown unit: {unit!r}")
    out = new_column_name(schema, p, f"{col}_offset")
    return lf.with_columns(pl.col(col).dt.offset_by(f"{amount}{suffix}").alias(out))


# ---------- Registry ----------


OPS: list[Operation] = [
    Operation(
        "derive_datetime_part", "Create date/time field", "DateTime", "data",
        [
            ParamSpec("column", "column_temporal", "From field"),
            ParamSpec(
                "part", "enum", "Create",
                options=["year", "month", "day", "hour", "weekday", "date"],
                default="year",
            ),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _derive_datetime_part,
        describe=lambda p: f"Create {p['new_name']} from {p['column']} ({p['part']})",
    ),
    Operation(
        "date_floor", "Round date down to unit", "DateTime", "data",
        [
            ParamSpec("column", "column_temporal", "From field"),
            ParamSpec(
                "unit", "enum", "Truncate to",
                options=["minute", "hour", "day", "week", "month", "quarter", "year"],
                default="day",
            ),
            ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
        ],
        _date_floor,
        describe=lambda p: f"Floor {p['column']} to {p.get('unit', 'day')}",
    ),
    Operation(
        "date_diff", "Difference between two dates", "DateTime", "data",
        [
            ParamSpec("left", "column_temporal", "First date"),
            ParamSpec("right", "column_temporal", "Minus date"),
            ParamSpec(
                "unit", "enum", "Unit",
                options=["seconds", "minutes", "hours", "days"], default="days",
            ),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _date_diff,
        describe=lambda p: f"{p['new_name']} = {p['left']} − {p['right']} ({p.get('unit', 'days')})",
    ),
    Operation(
        "date_offset", "Add / subtract time units", "DateTime", "data",
        [
            ParamSpec("column", "column_temporal", "From field"),
            ParamSpec("amount", "int", "Amount (negative = subtract)", default=1),
            ParamSpec(
                "unit", "enum", "Unit",
                options=["days", "weeks", "months", "years"], default="days",
            ),
            ParamSpec("new_name", "text", "New field name"),
        ],
        _date_offset,
        describe=lambda p: f"{p['column']} + {p.get('amount', 1)} {p.get('unit', 'days')}",
    ),
]
