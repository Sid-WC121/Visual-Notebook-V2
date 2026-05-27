"""Loose-string → typed-value parsing.

Ops that take a `value` parameter as text (filter_range, fill_null
constant, conditional values, …) all funnel through these helpers so
the parsing rules stay consistent.
"""

from __future__ import annotations

import datetime
from typing import Any

import polars as pl


def parse_loose_literal(value: Any) -> Any:
    """Best-effort parse of an arbitrary user input into a Python value.

    Order of attempts: bool → int → float → date → datetime → string.
    Returns the input untouched if already a typed value.
    """
    if value is None:
        return None
    if isinstance(value, (int, float, bool, datetime.date, datetime.datetime)):
        return value
    text = str(value).strip()
    if text == "":
        return ""
    lower = text.lower()
    if lower in {"true", "false"}:
        return lower == "true"
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    for parse in (datetime.datetime.fromisoformat, datetime.date.fromisoformat):
        try:
            return parse(text)
        except ValueError:
            pass
    return text


def parse_for_dtype(value: Any, dtype: pl.DataType) -> Any:
    """Coerce `value` to match a target Polars dtype.

    Raises for booleans that can't be interpreted. Other failures pass
    through to Polars (which will surface a clearer Polars-side error).
    """
    if value is None:
        return None
    if isinstance(value, str) and value.strip() == "":
        return ""
    if dtype.is_integer():
        return int(float(str(value)))
    if dtype.is_float():
        return float(str(value))
    if dtype == pl.Boolean:
        text = str(value).strip().lower()
        if text in {"true", "1", "yes", "y"}:
            return True
        if text in {"false", "0", "no", "n"}:
            return False
        raise ValueError(f"Cannot read {value!r} as true/false.")
    if dtype == pl.Date:
        return datetime.date.fromisoformat(str(value).strip())
    if dtype == pl.Datetime or dtype.is_temporal():
        return datetime.datetime.fromisoformat(str(value).strip())
    return str(value)


def stringify(v: Any) -> str:
    """Compact display representation; floats are formatted with %g."""
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)
