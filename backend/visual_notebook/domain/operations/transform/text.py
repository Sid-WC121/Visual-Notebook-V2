"""String-column operations (Text macro-category).

All ops here treat the chosen column as Utf8 (casting if needed) and
either replace it in place or create a new column based on `new_name`.
"""

from __future__ import annotations

from typing import Callable

import polars as pl

from .._shared import new_column_name, require_column
from ..base import Operation, ParamSpec


# ---------- Helpers ----------


def str_target_name(schema: pl.Schema, p: dict, col: str, suffix: str) -> str:
    """Either `new_name` from params, or replace `col` in-place if blank."""
    name = (p.get("new_name") or "").strip()
    if not name:
        return col  # in-place
    if name != col and name in schema:
        raise ValueError(f"Field {name!r} already exists. Pick another name.")
    return name or f"{col}_{suffix}"


def _str_unary(
    lf: pl.LazyFrame, p: dict, fn: Callable[[pl.Expr], pl.Expr], suffix: str
) -> pl.LazyFrame:
    """Apply a single-input string transform (upper/lower/trim)."""
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    out = str_target_name(schema, p, col, suffix)
    return lf.with_columns(fn(pl.col(col).cast(pl.Utf8)).alias(out))


# ---------- Ops ----------


def _str_upper(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.to_uppercase(), "upper")


def _str_lower(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.to_lowercase(), "lower")


def _str_trim(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.strip_chars(), "trim")


def _str_length(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    out = new_column_name(schema, p, f"{col}_length")
    return lf.with_columns(pl.col(col).cast(pl.Utf8).str.len_chars().alias(out))


def _str_replace(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    pattern = p.get("pattern")
    if pattern is None or (isinstance(pattern, str) and pattern == ""):
        raise ValueError("Replace needs a pattern.")
    replacement = p.get("replacement")
    replacement = "" if replacement is None else str(replacement)
    mode = (p.get("mode") or "literal").strip()
    out = str_target_name(schema, p, col, "replaced")
    return lf.with_columns(
        pl.col(col)
          .cast(pl.Utf8)
          .str.replace_all(str(pattern), replacement, literal=(mode == "literal"))
          .alias(out)
    )


def _str_substring(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    start = int(p.get("start", 0) or 0)
    length_raw = p.get("length")
    length = int(length_raw) if length_raw not in (None, "") else None
    out = new_column_name(schema, p, f"{col}_substring")
    expr = pl.col(col).cast(pl.Utf8).str.slice(start, length)
    return lf.with_columns(expr.alias(out))


def _str_split(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Two modes: list column (max_splits ≤ 0) or N exact columns."""
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    delim = p.get("delimiter")
    if not delim:
        raise ValueError("Split needs a delimiter.")
    n_raw = p.get("max_splits")
    try:
        max_splits = int(n_raw) if n_raw not in (None, "") else 0
    except (TypeError, ValueError):
        max_splits = 0
    if max_splits <= 0:
        # Return as a list column — user can explode later if desired.
        out = new_column_name(schema, p, f"{col}_parts")
        return lf.with_columns(pl.col(col).cast(pl.Utf8).str.split(str(delim)).alias(out))
    # Fixed N — produce that many columns using split_exact (extends with nulls).
    base = p.get("new_name") or f"{col}_part"
    base = str(base).strip() or f"{col}_part"
    if any(f"{base}_{i + 1}" in schema for i in range(max_splits)):
        raise ValueError(f"One of {base}_1..{base}_{max_splits} already exists.")
    parts = pl.col(col).cast(pl.Utf8).str.split_exact(str(delim), max_splits - 1)
    exprs = [parts.struct.field(f"field_{i}").alias(f"{base}_{i + 1}") for i in range(max_splits)]
    return lf.with_columns(exprs)


def _str_regex_extract(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    pattern = p.get("pattern")
    if not pattern:
        raise ValueError("Regex extract needs a pattern.")
    group_idx = int(p.get("group", 0))
    out = new_column_name(schema, p, f"{col}_extract")
    return lf.with_columns(pl.col(col).cast(pl.Utf8).str.extract(pattern, group_idx).alias(out))


# ---------- Registry ----------


_COL = lambda label="Column": ParamSpec("column", "column", label)  # noqa: E731
_NEW_OPT = lambda: ParamSpec(
    "new_name", "text_optional", "New field name (blank = in place)"
)
_NEW_REQ = lambda: ParamSpec("new_name", "text", "New field name")


OPS: list[Operation] = [
    Operation(
        "str_upper", "UPPERCASE", "Text", "data",
        [_COL(), _NEW_OPT()],
        _str_upper,
        describe=lambda p: f"UPPER({p['column']})",
    ),
    Operation(
        "str_lower", "lowercase", "Text", "data",
        [_COL(), _NEW_OPT()],
        _str_lower,
        describe=lambda p: f"lower({p['column']})",
    ),
    Operation(
        "str_trim", "Trim whitespace", "Text", "data",
        [_COL(), _NEW_OPT()],
        _str_trim,
        describe=lambda p: f"trim({p['column']})",
    ),
    Operation(
        "str_length", "String length", "Text", "data",
        [_COL(), _NEW_REQ()],
        _str_length,
        describe=lambda p: f"length({p['column']})",
    ),
    Operation(
        "str_replace", "Find & replace", "Text", "data",
        [
            _COL(),
            ParamSpec("pattern", "text", "Find"),
            ParamSpec("replacement", "text_optional", "Replace with"),
            ParamSpec("mode", "enum", "Match mode", options=["literal", "regex"], default="literal"),
            _NEW_OPT(),
        ],
        _str_replace,
        describe=lambda p: f"replace({p['column']}, {p.get('pattern', '?')!r})",
    ),
    Operation(
        "str_substring", "Substring (slice)", "Text", "data",
        [
            _COL(),
            ParamSpec("start", "int", "Start index (0-based)", default=0),
            ParamSpec("length", "int", "Length (chars)", default=10),
            _NEW_REQ(),
        ],
        _str_substring,
        describe=lambda p: f"{p['column']}[{p.get('start', 0)}:{p.get('length', 10)}]",
    ),
    Operation(
        "str_split", "Split by delimiter", "Text", "data",
        [
            _COL(),
            ParamSpec("delimiter", "text", "Delimiter"),
            ParamSpec("max_splits", "int", "Max splits (0 = list column; N = N columns)", default=0),
            ParamSpec("new_name", "text_optional", "Base name for split columns"),
        ],
        _str_split,
        describe=lambda p: f"split {p['column']} by {p.get('delimiter', '?')!r}",
    ),
    Operation(
        "str_regex_extract", "Regex extract", "Text", "data",
        [
            _COL(),
            ParamSpec("pattern", "text", "Pattern (regex)"),
            ParamSpec("group", "int", "Capture group", default=0),
            _NEW_REQ(),
        ],
        _str_regex_extract,
        describe=lambda p: f"Extract({p['column']}, /{p.get('pattern', '?')}/) → {p['new_name']}",
    ),
]
