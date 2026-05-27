"""Operation registry — single source of truth.

Op kinds:
  - "data" → `(lf: pl.LazyFrame, params: dict) -> pl.LazyFrame`
  - "viz"  → `(df: pl.DataFrame, params: dict) -> dict`     (ECharts option / Leaflet payload)
  - "view" → `(lf: pl.LazyFrame, params: dict) -> dict`     (read-only inspection)

The `params` schema for each operation is declarative (`ParamSpec`),
which lets the frontend auto-generate dialogs.
"""

from __future__ import annotations

import datetime
from dataclasses import asdict, dataclass
from typing import Any, Callable

import polars as pl

from visual_notebook.viz.catalog import (
    discover as _discover_viz,
    list_ids as _viz_ids,
    get_metadata as _viz_meta,
    get_apply as _viz_apply,
    make_param_specs,
)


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
    id: str
    label: str
    menu: str
    kind: str
    params: list[ParamSpec]
    apply: Callable[..., Any]


def _sort_by(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.sort(p["column"], descending=(p["order"] == "desc"))


def _keep_top_n(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    n = int(p["n"])
    if n < 1:
        raise ValueError("N must be at least 1.")
    return lf.head(n)


def _drop_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    if col not in lf.collect_schema():
        raise ValueError(f"Column not found: {col!r}")
    return lf.drop(col)


def _rename_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    new_name = (p.get("new_name") or "").strip()
    if not new_name:
        raise ValueError("New name cannot be empty.")
    schema = lf.collect_schema()
    if col not in schema:
        raise ValueError(f"Column not found: {col!r}")
    if new_name != col and new_name in schema:
        raise ValueError(f"Column {new_name!r} already exists — pick another name.")
    return lf.rename({col: new_name})


def _require_column(schema: pl.Schema, column: str, label: str = "Column") -> None:
    if column not in schema:
        raise ValueError(f"{label} not found: {column!r}")


def _new_column_name(schema: pl.Schema, p: dict, default: str) -> str:
    name = (p.get("new_name") or default).strip()
    if not name:
        raise ValueError("New field name cannot be empty.")
    if name in schema:
        raise ValueError(f"Field {name!r} already exists. Pick another name.")
    return name


def _parse_loose_literal(value: Any) -> Any:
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


def _parse_for_dtype(value: Any, dtype: pl.DataType) -> Any:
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


def _comparison_expr(
    lf: pl.LazyFrame,
    column: str,
    operator: str,
    value: Any,
    *,
    right_column: str | None = None,
    max_value: Any = None,
) -> pl.Expr:
    schema = lf.collect_schema()
    _require_column(schema, column)
    left = pl.col(column)
    dtype = schema[column]

    if right_column:
        _require_column(schema, right_column, "Comparison field")
        right = pl.col(right_column)
        if str(schema[right_column]) != str(dtype):
            right = right.cast(dtype, strict=False)
    else:
        right = pl.lit(_parse_for_dtype(value, dtype))

    if operator == "between":
        if right_column:
            raise ValueError("'Between' needs typed values, not another field.")
        low = _parse_for_dtype(value, dtype)
        high = _parse_for_dtype(max_value, dtype)
        try:
            if low > high:
                low, high = high, low
        except TypeError:
            pass
        return (left >= pl.lit(low)) & (left <= pl.lit(high))
    if operator == "=":
        return left == right
    if operator == "!=":
        return left != right
    if operator == ">":
        return left > right
    if operator == ">=":
        return left >= right
    if operator == "<":
        return left < right
    if operator == "<=":
        return left <= right
    raise ValueError(f"Unknown comparison: {operator!r}")


def _filter_range(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    if "operator" in p:
        compare_to = p.get("compare_to") or "value"
        right_column = (p.get("right_column") or "").strip()
        if compare_to != "column":
            right_column = ""
        expr = _comparison_expr(
            lf,
            p["column"],
            p["operator"],
            p.get("value"),
            right_column=right_column or None,
            max_value=p.get("max_value"),
        )
        return lf.filter(expr)

    col = p["column"]
    min_val: Any = p["min"]
    max_val: Any = p["max"]

    dtype = lf.collect_schema().get(col)
    if dtype is not None and dtype.is_temporal() and isinstance(min_val, str):
        for parse in (datetime.date.fromisoformat, datetime.datetime.fromisoformat):
            try:
                min_val = parse(min_val)
                max_val = parse(max_val)
                break
            except (ValueError, TypeError):
                continue

    try:
        if min_val is not None and max_val is not None and min_val > max_val:
            min_val, max_val = max_val, min_val
    except TypeError:
        pass

    return lf.filter((pl.col(col) >= min_val) & (pl.col(col) <= max_val))


def _derive_datetime_part(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    dtype = schema[col]
    if not dtype.is_temporal():
        raise ValueError("Pick a date/time field.")
    part = p["part"]
    out = _new_column_name(schema, p, f"{col}_{part}")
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


def _parse_mapping_pairs(text: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if "->" in line:
            left, right = line.split("->", 1)
        elif "=" in line:
            left, right = line.split("=", 1)
        elif "," in line:
            left, right = line.split(",", 1)
        else:
            raise ValueError(f"Cannot read mapping line: {raw_line!r}")
        mapping[left.strip()] = right.strip()
    if not mapping:
        raise ValueError("Add at least one value mapping.")
    return mapping


def _recode_values(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    out = (p.get("new_name") or col).strip()
    if not out:
        raise ValueError("Output field cannot be empty.")
    if out != col and out in schema:
        raise ValueError(f"Field {out!r} already exists. Pick another name.")
    mapping = _parse_mapping_pairs(p.get("mapping") or "")
    source = pl.col(col).cast(pl.Utf8)
    expr: pl.Expr | None = None
    for old, new in mapping.items():
        branch = pl.when(source == old).then(pl.lit(new))
        expr = branch if expr is None else expr.when(source == old).then(pl.lit(new))
    assert expr is not None
    return lf.with_columns(expr.otherwise(source).alias(out))


def _derive_conditional_value(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    out = _new_column_name(schema, p, "conditional_value")
    compare_to = p.get("compare_to") or "value"
    right_column = (p.get("right_column") or "").strip()
    if compare_to != "column":
        right_column = ""
    condition = _comparison_expr(
        lf,
        p["if_column"],
        p["operator"],
        p.get("if_value"),
        right_column=right_column or None,
    )
    then_value = _parse_loose_literal(p.get("then_value"))
    else_value = _parse_loose_literal(p.get("else_value"))
    return lf.with_columns(
        pl.when(condition)
        .then(pl.lit(then_value))
        .otherwise(pl.lit(else_value))
        .alias(out)
    )


# ── time-series & advanced analytics ──────────────────────────────────

def _lag_lead(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    n = int(p.get("n", 1))
    direction = p.get("direction", "lag")
    by = p.get("by") or ""
    expr = pl.col(col).shift(n) if direction == "lag" else pl.col(col).shift(-n)
    if by:
        schema = lf.collect_schema()
        _require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _cumulative(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    agg = (p.get("agg") or "sum").strip().lower()
    c = pl.col(col)
    if agg == "sum":
        expr = c.cum_sum()
    elif agg == "mean":
        expr = c.cum_sum() / pl.int_range(1, pl.count() + 1)
    elif agg == "min":
        expr = c.cum_min()
    elif agg == "max":
        expr = c.cum_max()
    else:
        raise ValueError(f"Unknown cumulative function: {agg!r}")
    by = p.get("by") or ""
    if by:
        schema = lf.collect_schema()
        _require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _pct_change(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    n = int(p.get("n", 1))
    by = p.get("by") or ""
    expr = (pl.col(col) / pl.col(col).shift(n) - 1) * 100
    if by:
        schema = lf.collect_schema()
        _require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _normalize(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    method = (p.get("method") or "min_max").strip().lower()
    by = p.get("by") or ""
    c = pl.col(col)
    if method == "min_max":
        expr = (c - c.min()) / (c.max() - c.min()).replace({0: None})
    elif method == "z_score":
        expr = (c - c.mean()) / c.std().replace({0: None})
    else:
        raise ValueError(f"Unknown normalize method: {method!r}")
    if by:
        schema = lf.collect_schema()
        _require_column(schema, by)
        expr = expr.over(by)
    return lf.with_columns(expr.alias(out))


def _quantile_bin(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    q = int(p.get("quantiles", 4))
    labels = p.get("labels") or ""
    c = pl.col(col)
    qcuts = [i / q for i in range(1, q)]
    breaks = c.quantile(qcuts, interpolation="nearest")
    expr = c.qcut(qcuts, labels=labels.split(",") if labels else None, break_point_label="bp")
    return lf.with_columns(expr.alias(out))


def _str_regex_extract(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    col = p["column"]
    out = p["new_name"]
    pattern = p["pattern"]
    group_idx = int(p.get("group", 0))
    return lf.with_columns(pl.col(col).str.extract(pattern, group_idx).alias(out))


def _explode(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    cols = p.get("columns") or []
    return lf.explode(cols)


_DTYPE_MAP: dict[str, pl.DataType] = {
    "Int64": pl.Int64,
    "Float64": pl.Float64,
    "Utf8": pl.Utf8,
    "Boolean": pl.Boolean,
    "Date": pl.Date,
    "Datetime": pl.Datetime,
}


def _cast_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    target = p.get("target_dtype")
    if target not in _DTYPE_MAP:
        raise ValueError(f"Unknown target type: {target!r}")
    target_dtype = _DTYPE_MAP[target]
    # strict=False so unparseable values become null instead of raising.
    return lf.with_columns(pl.col(col).cast(target_dtype, strict=False))


def _fill_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    strategy = (p.get("strategy") or "constant").strip()
    expr = pl.col(col)
    if strategy == "constant":
        raw = p.get("value")
        if raw is None or (isinstance(raw, str) and raw.strip() == ""):
            raise ValueError("Constant strategy requires a value.")
        value = _parse_for_dtype(raw, schema[col])
        return lf.with_columns(expr.fill_null(pl.lit(value)))
    if strategy == "mean":
        if not schema[col].is_numeric():
            raise ValueError("Mean fill requires a numeric column.")
        return lf.with_columns(expr.fill_null(expr.mean()))
    if strategy == "median":
        if not schema[col].is_numeric():
            raise ValueError("Median fill requires a numeric column.")
        return lf.with_columns(expr.fill_null(expr.median()))
    if strategy == "mode":
        # Mode returns a list — take the first.
        return lf.with_columns(expr.fill_null(expr.mode().first()))
    if strategy == "forward":
        return lf.with_columns(expr.forward_fill())
    if strategy == "backward":
        return lf.with_columns(expr.backward_fill())
    raise ValueError(f"Unknown fill strategy: {strategy!r}")


def _drop_duplicates(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    cols = p.get("columns") or []
    if not cols:
        return lf.unique(maintain_order=True)
    schema = lf.collect_schema()
    missing = [c for c in cols if c not in schema]
    if missing:
        raise ValueError(f"Column(s) not found: {', '.join(missing)}")
    return lf.unique(subset=cols, maintain_order=True)


def _sample_rows(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    method = (p.get("method") or "count").strip()
    seed_raw = p.get("seed")
    try:
        seed = int(seed_raw) if seed_raw not in (None, "") else None
    except (TypeError, ValueError):
        seed = None
    df = lf.collect()
    if method == "count":
        n_raw = p.get("n")
        if n_raw is None or (isinstance(n_raw, str) and not str(n_raw).strip()):
            raise ValueError("Sample requires an N value.")
        n = int(n_raw)
        if n < 1:
            raise ValueError("N must be at least 1.")
        n = min(n, df.height)
        sampled = df.sample(n=n, seed=seed)
    elif method == "fraction":
        f_raw = p.get("fraction")
        try:
            f = float(f_raw)
        except (TypeError, ValueError):
            raise ValueError("Fraction must be a number between 0 and 1.")
        if not (0 < f <= 1):
            raise ValueError("Fraction must be between 0 (exclusive) and 1 (inclusive).")
        sampled = df.sample(fraction=f, seed=seed)
    else:
        raise ValueError(f"Unknown sample method: {method!r}")
    return sampled.lazy()


def _create_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Unified math / concat over multiple input columns."""
    schema = lf.collect_schema()
    out = _new_column_name(schema, p, "new_field")
    inputs = p.get("inputs") or []
    if len(inputs) < 2:
        raise ValueError("Create column needs at least two source fields.")
    for c in inputs:
        _require_column(schema, c)
    op = (p.get("operator") or "+").strip()

    if op == "concat":
        # Cast all sources to Utf8, join with separator.
        sep = p.get("separator")
        sep = "" if sep is None else str(sep)
        parts: list[pl.Expr] = []
        for i, c in enumerate(inputs):
            if i > 0 and sep:
                parts.append(pl.lit(sep))
            parts.append(pl.col(c).cast(pl.Utf8))
        expr = pl.concat_str(parts, ignore_nulls=False)
        return lf.with_columns(expr.alias(out))

    # Arithmetic — require numeric inputs.
    for c in inputs:
        if not schema[c].is_numeric():
            raise ValueError(f"Field {c!r} is not numeric — required for {op}.")
    expr: pl.Expr = pl.col(inputs[0])
    for c in inputs[1:]:
        right = pl.col(c)
        if op == "+":
            expr = expr + right
        elif op == "-":
            expr = expr - right
        elif op == "*":
            expr = expr * right
        elif op == "/":
            expr = expr / right
        elif op == "%":
            expr = expr % right
        else:
            raise ValueError(f"Unknown operator: {op!r}")
    return lf.with_columns(expr.alias(out))


# ---------- String column ops ----------


def _str_target_name(schema: pl.Schema, p: dict, col: str, suffix: str) -> str:
    """Either `new_name` from params, or replace `col` in-place if blank."""
    name = (p.get("new_name") or "").strip()
    if not name:
        return col  # in-place
    if name != col and name in schema:
        raise ValueError(f"Field {name!r} already exists. Pick another name.")
    return name or f"{col}_{suffix}"


def _str_unary(lf: pl.LazyFrame, p: dict, fn: Callable[[pl.Expr], pl.Expr], suffix: str) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    out = _str_target_name(schema, p, col, suffix)
    return lf.with_columns(fn(pl.col(col).cast(pl.Utf8)).alias(out))


def _str_upper(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.to_uppercase(), "upper")


def _str_lower(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.to_lowercase(), "lower")


def _str_trim(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _str_unary(lf, p, lambda e: e.str.strip_chars(), "trim")


def _str_length(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    out = _new_column_name(schema, p, f"{col}_length")
    return lf.with_columns(pl.col(col).cast(pl.Utf8).str.len_chars().alias(out))


def _str_replace(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    pattern = p.get("pattern")
    if pattern is None or (isinstance(pattern, str) and pattern == ""):
        raise ValueError("Replace needs a pattern.")
    replacement = p.get("replacement")
    replacement = "" if replacement is None else str(replacement)
    mode = (p.get("mode") or "literal").strip()
    out = _str_target_name(schema, p, col, "replaced")
    return lf.with_columns(
        pl.col(col).cast(pl.Utf8).str.replace_all(str(pattern), replacement, literal=(mode == "literal")).alias(out)
    )


def _str_substring(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    start = int(p.get("start", 0) or 0)
    length_raw = p.get("length")
    length = int(length_raw) if length_raw not in (None, "") else None
    out = _new_column_name(schema, p, f"{col}_substring")
    expr = pl.col(col).cast(pl.Utf8).str.slice(start, length)
    return lf.with_columns(expr.alias(out))


def _str_split(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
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
        out = _new_column_name(schema, p, f"{col}_parts")
        return lf.with_columns(pl.col(col).cast(pl.Utf8).str.split(str(delim)).alias(out))
    # Fixed N — produce that many columns using split_exact (extends with nulls).
    base = p.get("new_name") or f"{col}_part"
    base = str(base).strip() or f"{col}_part"
    if any(f"{base}_{i + 1}" in schema for i in range(max_splits)):
        raise ValueError(f"One of {base}_1..{base}_{max_splits} already exists.")
    parts = pl.col(col).cast(pl.Utf8).str.split_exact(str(delim), max_splits - 1)
    exprs = [parts.struct.field(f"field_{i}").alias(f"{base}_{i + 1}") for i in range(max_splits)]
    return lf.with_columns(exprs)


# ---------- DateTime ops ----------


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
    _require_column(schema, col)
    if not schema[col].is_temporal():
        raise ValueError("Pick a date/time field.")
    unit = (p.get("unit") or "day").strip()
    if unit not in _DATE_TRUNCATE_MAP:
        raise ValueError(f"Unknown unit: {unit!r}")
    interval = _DATE_TRUNCATE_MAP[unit]
    out = _str_target_name(schema, p, col, f"floor_{unit}")
    return lf.with_columns(pl.col(col).dt.truncate(interval).alias(out))


def _date_diff(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    left = p["left"]
    right = p["right"]
    _require_column(schema, left, "First field")
    _require_column(schema, right, "Second field")
    if not (schema[left].is_temporal() and schema[right].is_temporal()):
        raise ValueError("Date diff needs two date/time fields.")
    unit = (p.get("unit") or "days").strip()
    out = _new_column_name(schema, p, f"{left}_minus_{right}")
    seconds = (pl.col(left) - pl.col(right)).dt.total_seconds()
    divisors = {"seconds": 1, "minutes": 60, "hours": 3600, "days": 86400}
    if unit not in divisors:
        raise ValueError(f"Unknown duration unit: {unit!r}")
    expr = seconds / divisors[unit] if divisors[unit] != 1 else seconds
    return lf.with_columns(expr.alias(out))


_DATE_OFFSET_SUFFIX = {"days": "d", "weeks": "w", "months": "mo", "years": "y"}


def _date_offset(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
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
    out = _new_column_name(schema, p, f"{col}_offset")
    return lf.with_columns(pl.col(col).dt.offset_by(f"{amount}{suffix}").alias(out))


# ---------- Geo filter ----------


# ---------- Stats / Window ----------


def _value_counts(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Distinct values + count + percentage for one column.
    Returns a new table replacing the current state (like a group_by)."""
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    total = pl.len().alias("__total__")
    out = (
        lf.group_by(col)
          .agg(pl.len().alias("count"))
          .with_columns((pl.col("count") / pl.col("count").sum() * 100).alias("pct"))
          .sort("count", descending=True)
    )
    _ = total  # not used in the final select, kept for clarity
    return out


def _summary_stats(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Polars `describe()` for all numeric columns — returns a new table
    with rows = statistic (count/mean/std/min/25%/50%/75%/max), cols =
    each numeric column. Non-numeric columns are dropped."""
    schema = lf.collect_schema()
    numeric_cols = [c for c, dt in schema.items() if dt.is_numeric()]
    if not numeric_cols:
        raise ValueError("No numeric columns to describe.")
    df = lf.select(numeric_cols).collect()
    return df.describe().lazy()


def _rolling_window(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Rolling aggregation over a window of N rows. Optionally sorted by
    a column first (most time-series flows want this)."""
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Rolling window needs a numeric column.")
    agg = (p.get("agg") or "mean").strip()
    try:
        window = int(p["window_size"])
    except (TypeError, ValueError, KeyError):
        raise ValueError("Pick a positive window size.")
    if window < 2:
        raise ValueError("Window size must be at least 2.")
    sort_by = (p.get("sort_by") or "").strip() or None
    out = _new_column_name(schema, p, f"{col}_rolling_{agg}_{window}")
    base = pl.col(col)
    if agg == "mean":
        expr = base.rolling_mean(window_size=window, min_samples=1)
    elif agg == "sum":
        expr = base.rolling_sum(window_size=window, min_samples=1)
    elif agg == "std":
        expr = base.rolling_std(window_size=window, min_samples=1)
    elif agg == "min":
        expr = base.rolling_min(window_size=window, min_samples=1)
    elif agg == "max":
        expr = base.rolling_max(window_size=window, min_samples=1)
    else:
        raise ValueError(f"Unknown rolling agg: {agg!r}")
    if sort_by:
        _require_column(schema, sort_by, "Sort field")
        lf = lf.sort(sort_by)
    return lf.with_columns(expr.alias(out))


def _pct_of_total(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Percentage of total for a value column, optionally partitioned by
    one or more group keys (Tableau's "% of total" pattern)."""
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError("Need a numeric column.")
    partition = p.get("partition_by") or []
    if isinstance(partition, str):
        partition = [partition] if partition else []
    for c in partition:
        _require_column(schema, c, "Partition field")
    out = _new_column_name(schema, p, f"{col}_pct")
    if partition:
        denom = pl.col(col).sum().over(partition)
    else:
        denom = pl.col(col).sum()
    return lf.with_columns((pl.col(col) / denom * 100).alias(out))


def _rank(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Rank rows by a column. Method: dense/ordinal/min/max/average.
    Optionally partitioned (e.g. rank within each region)."""
    schema = lf.collect_schema()
    col = p["column"]
    _require_column(schema, col)
    method = (p.get("method") or "dense").strip()
    descending = (p.get("order") or "asc") == "desc"
    partition = p.get("partition_by") or []
    if isinstance(partition, str):
        partition = [partition] if partition else []
    for c in partition:
        _require_column(schema, c, "Partition field")
    out = _new_column_name(schema, p, f"{col}_rank")
    rank_expr = pl.col(col).rank(method=method, descending=descending)
    if partition:
        rank_expr = pl.col(col).rank(method=method, descending=descending).over(partition)
    return lf.with_columns(rank_expr.alias(out))


# ---------- Composite filter (AND-of-conditions) OR'd together ----------


def _build_condition_expr(lf: pl.LazyFrame, cond: dict) -> pl.Expr:
    """One row of a composite-condition builder."""
    column = (cond.get("column") or "").strip()
    if not column:
        raise ValueError("Each condition needs a column.")
    operator = (cond.get("operator") or "=").strip()
    raw_value = cond.get("value")
    return _comparison_expr(lf, column, operator, raw_value)


def _build_groups_expr(lf: pl.LazyFrame, groups: list) -> pl.Expr:
    """Compose `(c1 AND c2 ...) OR (c3 AND c4 ...) OR ...` from a nested
    structure of `Condition[][]`. Used by `filter_composite`."""
    group_exprs: list[pl.Expr] = []
    for group in groups or []:
        conds = list(group or [])
        if not conds:
            continue
        and_expr: pl.Expr | None = None
        for cond in conds:
            expr = _build_condition_expr(lf, cond)
            and_expr = expr if and_expr is None else and_expr & expr
        if and_expr is not None:
            group_exprs.append(and_expr)
    if not group_exprs:
        raise ValueError("All condition groups were empty.")
    final = group_exprs[0]
    for e in group_exprs[1:]:
        final = final | e
    return final


def _filter_composite(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    groups = p.get("groups") or []
    if not groups:
        raise ValueError("Add at least one condition group.")
    return lf.filter(_build_groups_expr(lf, groups))


def _pivot_wider(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Long → wide. `on` column's distinct values become new columns,
    `values` get aggregated into the cells, keyed by the `index` columns.
    Polars `pivot` is eager-only, so we materialise and re-wrap as lazy."""
    schema = lf.collect_schema()
    index_cols = p.get("index") or []
    on_col = p.get("on")
    values_col = p.get("values")
    agg = (p.get("aggregate") or "sum").strip()
    if not index_cols:
        raise ValueError("Pivot needs at least one index column.")
    if not on_col:
        raise ValueError("Pick a column to expand (its values become new columns).")
    if not values_col:
        raise ValueError("Pick a values column.")
    _require_column(schema, on_col, "Expand column")
    _require_column(schema, values_col, "Values column")
    for c in index_cols:
        _require_column(schema, c, "Index column")
    df = lf.collect()
    pivoted = df.pivot(
        on=on_col,
        index=list(index_cols),
        values=values_col,
        aggregate_function=agg,  # type: ignore[arg-type]
    )
    return pivoted.lazy()


def _unpivot_longer(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Wide → long. The `on` value columns are stacked into two new
    columns: `variable_name` (column name) and `value_name` (cell value).
    `index` columns are kept as-is."""
    schema = lf.collect_schema()
    index_cols = p.get("index") or []
    value_cols = p.get("on") or []
    variable_name = (p.get("variable_name") or "variable").strip() or "variable"
    value_name = (p.get("value_name") or "value").strip() or "value"
    if not value_cols:
        raise ValueError("Unpivot needs at least one column to stack.")
    for c in list(index_cols) + list(value_cols):
        _require_column(schema, c)
    return lf.unpivot(
        on=list(value_cols),
        index=list(index_cols) or None,
        variable_name=variable_name,
        value_name=value_name,
    )


def _filter_geo_area(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    lat = p["lat_column"]
    lon = p["lon_column"]
    _require_column(schema, lat, "Latitude")
    _require_column(schema, lon, "Longitude")
    lat_min = float(p["lat_min"])
    lat_max = float(p["lat_max"])
    lon_min = float(p["lon_min"])
    lon_max = float(p["lon_max"])
    if lat_min > lat_max:
        lat_min, lat_max = lat_max, lat_min
    if lon_min > lon_max:
        lon_min, lon_max = lon_max, lon_min
    return lf.filter(
        (pl.col(lat) >= lat_min)
        & (pl.col(lat) <= lat_max)
        & (pl.col(lon) >= lon_min)
        & (pl.col(lon) <= lon_max)
    )


def _filter_equals(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).cast(pl.Utf8) == str(p["value"]))


def _filter_in_values(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    values = p["values"] or []
    if not values:
        return lf
    return lf.filter(pl.col(p["column"]).cast(pl.Utf8).is_in([str(v) for v in values]))


def _filter_text_contains(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    text = p.get("text") or ""
    if not text:
        return lf
    return lf.filter(
        pl.col(p["column"]).cast(pl.Utf8).str.contains(text, literal=True)
    )


def _filter_not_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).is_not_null())


def _filter_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return lf.filter(pl.col(p["column"]).is_null())


def _drop_rows_any_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Drop rows that contain at least one null in any of `columns`
    (or any column at all if `columns` is empty / unset)."""
    cols = p.get("columns") or []
    if not cols:
        return lf.drop_nulls()
    schema = lf.collect_schema()
    missing = [c for c in cols if c not in schema]
    if missing:
        raise ValueError(f"Column(s) not found: {', '.join(missing)}")
    return lf.drop_nulls(subset=cols)


def _keep_rows_any_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Keep only rows that have at least one null among `columns`
    (or any column at all if `columns` is empty / unset)."""
    cols = p.get("columns") or []
    schema = lf.collect_schema()
    if not cols:
        cols = list(schema)
    missing = [c for c in cols if c not in schema]
    if missing:
        raise ValueError(f"Column(s) not found: {', '.join(missing)}")
    if not cols:
        return lf
    return lf.filter(pl.any_horizontal([pl.col(c).is_null() for c in cols]))


def _resolve_secondary_lf(p: dict) -> tuple[pl.LazyFrame, str]:
    """Pull the secondary LazyFrame out of the injected controller.

    Join/union ops need access to the session's secondary datasets.
    The Controller injects itself into params under `__controller__`
    before delegating to the op function. Returns `(lf, name)`.
    """
    ctrl = p.get("__controller__")
    name = p.get("secondary_dataset")
    if ctrl is None:
        raise ValueError("Internal error: controller not injected for join op.")
    if not name:
        raise ValueError("Pick a secondary dataset to join with.")
    ds = ctrl.get_secondary(name)
    return ds.lf, name


def _resolve_keys(
    primary_schema: pl.Schema,
    secondary_schema: pl.Schema,
    p: dict,
) -> tuple[str, str]:
    left_on = (p.get("left_on") or "").strip()
    right_on = (p.get("right_on") or "").strip()
    if not left_on:
        raise ValueError("Pick a primary key column.")
    if not right_on:
        raise ValueError("Pick a secondary key column.")
    if left_on not in primary_schema:
        raise ValueError(f"Primary key not found: {left_on!r}")
    if right_on not in secondary_schema:
        raise ValueError(f"Secondary key not found: {right_on!r}")
    return left_on, right_on


def _cast_join_keys(
    lf: pl.LazyFrame, right_lf: pl.LazyFrame, left_on: str, right_on: str
) -> tuple[pl.LazyFrame, pl.LazyFrame]:
    """Cast both keys to Utf8 if their dtypes differ — robust to silent mismatches."""
    p_dtype = lf.collect_schema()[left_on]
    s_dtype = right_lf.collect_schema()[right_on]
    if str(p_dtype) != str(s_dtype):
        lf = lf.with_columns(pl.col(left_on).cast(pl.Utf8))
        right_lf = right_lf.with_columns(pl.col(right_on).cast(pl.Utf8))
    return lf, right_lf


def _do_join(lf: pl.LazyFrame, p: dict, how: str) -> pl.LazyFrame:
    right_lf, ds_name = _resolve_secondary_lf(p)
    left_on, right_on = _resolve_keys(lf.collect_schema(), right_lf.collect_schema(), p)
    lf, right_lf = _cast_join_keys(lf, right_lf, left_on, right_on)
    suffix = f" ({ds_name})"
    return lf.join(right_lf, left_on=left_on, right_on=right_on, how=how, suffix=suffix)


def _join_inner(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="inner")


def _join_left(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="left")


def _join_outer(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    return _do_join(lf, p, how="full")


def _join_anti(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    right_lf, _ = _resolve_secondary_lf(p)
    left_on, right_on = _resolve_keys(lf.collect_schema(), right_lf.collect_schema(), p)
    lf, right_lf = _cast_join_keys(lf, right_lf, left_on, right_on)
    return lf.join(right_lf, left_on=left_on, right_on=right_on, how="anti")


def _union_rows(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Concat vertically. Uses diagonal_relaxed to tolerate missing columns
    on either side (they become null), which matches Tableau's union UX."""
    right_lf, _ = _resolve_secondary_lf(p)
    return pl.concat([lf, right_lf], how="diagonal_relaxed")


def _group_by(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    by_raw = p["by"]
    # Backward-compat: accept either a single column name (str) or a list.
    if isinstance(by_raw, str):
        by_cols = [by_raw] if by_raw else []
    else:
        by_cols = list(by_raw or [])
    schema = lf.collect_schema()

    if not by_cols:
        raise ValueError("Pick at least one column to group by.")
    missing = [c for c in by_cols if c not in schema]
    if missing:
        raise ValueError(f"Group-by column(s) not found: {', '.join(missing)}")

    # ---- multi-agg mode (preferred when `aggregations` is provided) ----
    aggregations = p.get("aggregations") or []
    if aggregations:
        agg_exprs: list[pl.Expr] = []
        for spec in aggregations:
            agg_name = (spec.get("agg") or "").strip()
            tgt = (spec.get("column") or "").strip()
            if agg_name == "count":
                # `column` is decorative — count is row-count of the group.
                alias = tgt or "count"
                agg_exprs.append(pl.len().alias(f"{alias}_count" if tgt else "count"))
                continue
            if not tgt:
                raise ValueError(f"Aggregation '{agg_name}' needs a column.")
            if tgt not in schema:
                raise ValueError(f"Aggregation target not found: {tgt!r}")
            tgt_expr = pl.col(tgt)
            if agg_name in ("sum", "mean") and not schema[tgt].is_numeric():
                raise ValueError(
                    f"Aggregation '{agg_name}' on {tgt!r} requires a numeric column "
                    f"(got {schema[tgt]})."
                )
            agg_map = {
                "sum":  tgt_expr.sum(),
                "mean": tgt_expr.mean(),
                "min":  tgt_expr.min(),
                "max":  tgt_expr.max(),
            }
            if agg_name not in agg_map:
                raise ValueError(f"Unknown aggregation: {agg_name!r}")
            agg_exprs.append(agg_map[agg_name].alias(f"{tgt}_{agg_name}"))
        return lf.group_by(by_cols).agg(agg_exprs).sort(by_cols)

    # ---- legacy single-agg mode ----
    target = (p.get("target") or "").strip() or None
    agg = p["agg"]

    if agg == "count":
        return lf.group_by(by_cols).agg(pl.len().alias("count")).sort(by_cols)

    if not target:
        raise ValueError(f"Aggregation '{agg}' requires a target column.")
    if target not in schema:
        raise ValueError(f"Target column not found: {target!r}")
    target_dtype = schema[target]
    if agg in ("sum", "mean") and not target_dtype.is_numeric():
        raise ValueError(
            f"Aggregation '{agg}' requires a numeric target column "
            f"(got {target_dtype})."
        )

    expr = pl.col(target)
    agg_map = {
        "sum":  expr.sum(),
        "mean": expr.mean(),
        "min":  expr.min(),
        "max":  expr.max(),
    }
    if agg not in agg_map:
        raise ValueError(f"Unknown aggregation: {agg!r}")
    return (
        lf.group_by(by_cols)
          .agg(agg_map[agg].alias(f"{target}_{agg}"))
          .sort(by_cols)
    )


def _view_schema(lf: pl.LazyFrame, p: dict) -> dict:
    """Schema as a structured payload — frontend renders it."""
    schema = lf.collect_schema()
    null_exprs = [pl.col(c).null_count().alias(f"__nulls__{c}") for c in schema]
    range_exprs = []
    range_cols: list[str] = []
    for c, dt in schema.items():
        if dt.is_numeric() or dt.is_temporal():
            range_cols.append(c)
            range_exprs.append(pl.col(c).min().alias(f"__min__{c}"))
            range_exprs.append(pl.col(c).max().alias(f"__max__{c}"))
    try:
        stats = lf.select(*null_exprs, *range_exprs).collect().row(0, named=True)
    except Exception:  # noqa: BLE001
        stats = {}
    columns = []
    for name, dt in schema.items():
        nulls = int(stats.get(f"__nulls__{name}", 0) or 0)
        kind = (
            "numeric" if dt.is_numeric()
            else "temporal" if dt.is_temporal()
            else "boolean" if dt == pl.Boolean
            else "categorical" if dt in (pl.Utf8, pl.Categorical)
            else "other"
        )
        col_payload = {"name": name, "type": kind, "dtype": str(dt), "nulls": nulls}
        if name in range_cols:
            mn = stats.get(f"__min__{name}")
            mx = stats.get(f"__max__{name}")
            col_payload["min"] = _stringify(mn)
            col_payload["max"] = _stringify(mx)
        columns.append(col_payload)
    return {"kind": "schema", "columns": columns}


def _view_row_count(lf: pl.LazyFrame, p: dict) -> dict:
    n = int(lf.select(pl.len()).collect().item())
    return {"kind": "row_count", "count": n}


def _stringify(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


def _build_viz_operations() -> list[Operation]:
    """Dynamically build Operation objects from discovered viz modules."""
    _discover_viz()
    ops: list[Operation] = []
    for viz_id in _viz_ids():
        meta = _viz_meta(viz_id)
        apply_fn = _viz_apply(viz_id)
        params = [ParamSpec(**p) for p in make_param_specs(meta)]
        ops.append(
            Operation(
                id=meta.id,
                label=meta.label,
                menu="Visualize",
                kind="viz",
                params=params,
                apply=apply_fn,
            )
        )
    return ops


OPERATIONS: list[Operation] = [
    Operation("sort_by", "Sort by column", "Data", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("order", "enum", "Order", options=["asc", "desc"]),
    ], _sort_by),
    Operation("keep_top_n", "Keep top N rows", "Data", "data", [
        ParamSpec("n", "int", "N", default=100),
    ], _keep_top_n),
    Operation("drop_column", "Drop column", "Data", "data", [
        ParamSpec("column", "column", "Column"),
    ], _drop_column),
    Operation("rename_column", "Rename column", "Data", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("new_name", "text", "New name"),
    ], _rename_column),
    Operation("cast_column", "Cast column type", "Data", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("target_dtype", "enum", "Target type",
                  options=["Int64", "Float64", "Utf8", "Boolean", "Date", "Datetime"],
                  default="Utf8"),
    ], _cast_column),
    Operation("fill_null", "Fill nulls in column", "Data", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("strategy", "enum", "Strategy",
                  options=["constant", "mean", "median", "mode", "forward", "backward"],
                  default="constant"),
        ParamSpec("value", "text_optional", "Value (constant strategy only)"),
    ], _fill_null),
    Operation("drop_duplicates", "Drop duplicate rows", "Data", "data", [
        ParamSpec("columns", "columns_multi",
                  "Subset of columns (optional — leave empty for all)"),
    ], _drop_duplicates),
    Operation("sample_rows", "Sample random rows", "Data", "data", [
        ParamSpec("method", "enum", "Method",
                  options=["count", "fraction"], default="count"),
        ParamSpec("n", "int", "N (count method)", default=100),
        ParamSpec("fraction", "number", "Fraction 0–1 (fraction method)", default=0.1),
        ParamSpec("seed", "int", "Seed (reproducibility)", default=42),
    ], _sample_rows),

    Operation("filter_range", "Keep rows where", "Filter", "data", [
        ParamSpec("column", "column", "Field"),
        ParamSpec(
            "operator", "enum", "Condition",
            options=["between", "=", "!=", ">", ">=", "<", "<="],
            default="between",
        ),
        ParamSpec("compare_to", "enum", "Compare to",
                  options=["value", "column"], default="value"),
        ParamSpec("value", "text_optional", "Value / lower value"),
        ParamSpec("max_value", "text_optional", "Upper value (between only)"),
        ParamSpec("right_column", "column_optional", "Other field (optional)"),
    ], _filter_range),
    Operation("filter_equals", "Filter by value (equals)", "Filter", "data", [
        ParamSpec("column", "column_categorical", "Column"),
        ParamSpec("value", "value_from_column", "Value", depends_on="column"),
    ], _filter_equals),
    Operation("filter_in_values", "Filter by multiple values (in)", "Filter", "data", [
        ParamSpec("column", "column_categorical", "Column"),
        ParamSpec("values", "multi_values_from_column", "Values", depends_on="column"),
    ], _filter_in_values),
    Operation("filter_text_contains", "Filter by text contains", "Filter", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("text", "text", "Substring"),
    ], _filter_text_contains),
    Operation("filter_not_null", "Drop nulls in column", "Filter", "data", [
        ParamSpec("column", "column", "Column"),
    ], _filter_not_null),
    Operation("filter_null", "Keep only nulls", "Filter", "data", [
        ParamSpec("column", "column", "Column"),
    ], _filter_null),
    Operation("drop_rows_any_null", "Drop rows with any null", "Filter", "data", [
        ParamSpec(
            "columns", "columns_multi",
            "Restrict to columns (optional — leave empty for all)",
        ),
    ], _drop_rows_any_null),
    Operation("keep_rows_any_null", "Keep rows with any null", "Filter", "data", [
        ParamSpec(
            "columns", "columns_multi",
            "Restrict to columns (optional — leave empty for all)",
        ),
    ], _keep_rows_any_null),
    Operation("filter_geo_area", "Keep points in area (bounding box)", "Filter", "data", [
        ParamSpec("lat_column", "column_numeric", "Latitude column"),
        ParamSpec("lon_column", "column_numeric", "Longitude column"),
        ParamSpec("lat_min", "number", "Lat min"),
        ParamSpec("lat_max", "number", "Lat max"),
        ParamSpec("lon_min", "number", "Lon min"),
        ParamSpec("lon_max", "number", "Lon max"),
    ], _filter_geo_area),

    Operation("join_inner", "Inner join", "Join", "data", [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
        ParamSpec("left_on", "column", "Primary key"),
        ParamSpec("right_on", "secondary_column", "Secondary key",
                  depends_on="secondary_dataset"),
    ], _join_inner),
    Operation("join_left", "Left join", "Join", "data", [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
        ParamSpec("left_on", "column", "Primary key"),
        ParamSpec("right_on", "secondary_column", "Secondary key",
                  depends_on="secondary_dataset"),
    ], _join_left),
    Operation("join_outer", "Outer (full) join", "Join", "data", [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
        ParamSpec("left_on", "column", "Primary key"),
        ParamSpec("right_on", "secondary_column", "Secondary key",
                  depends_on="secondary_dataset"),
    ], _join_outer),
    Operation("join_anti", "Anti join (rows NOT in secondary)", "Join", "data", [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
        ParamSpec("left_on", "column", "Primary key"),
        ParamSpec("right_on", "secondary_column", "Secondary key",
                  depends_on="secondary_dataset"),
    ], _join_anti),
    Operation("union_rows", "Union (concat rows)", "Join", "data", [
        ParamSpec("secondary_dataset", "secondary_dataset", "With dataset"),
    ], _union_rows),

    Operation("group_by", "Group by + aggregate", "Group", "data", [
        ParamSpec("by", "columns_multi", "Group by (one or more)"),
        ParamSpec("aggregations", "multi_agg",
                  "Aggregations (column + function pairs)"),
        # Legacy single-agg fields kept for backward-compat with persisted notebooks.
        # The frontend can hide them when `aggregations` is non-empty.
        ParamSpec("target", "column_optional", "(legacy) Single target column"),
        ParamSpec("agg", "enum", "(legacy) Single aggregation",
                  options=["count", "sum", "mean", "min", "max"], default="count"),
    ], _group_by),

    Operation("value_counts", "Distinct values + counts", "Stats", "data", [
        ParamSpec("column", "column", "Column"),
    ], _value_counts),
    Operation("summary_stats", "Summary statistics (describe)", "Stats", "data", [],
              _summary_stats),

    Operation("rolling_window", "Rolling window", "Window", "data", [
        ParamSpec("column", "column_numeric", "Column"),
        ParamSpec("window_size", "int", "Window size (rows)", default=7),
        ParamSpec("agg", "enum", "Aggregation",
                  options=["mean", "sum", "std", "min", "max"], default="mean"),
        ParamSpec("sort_by", "column_optional", "Sort by (optional)"),
        ParamSpec("new_name", "text_optional", "New field name (optional)"),
    ], _rolling_window),
    Operation("pct_of_total", "% of total", "Window", "data", [
        ParamSpec("column", "column_numeric", "Value column"),
        ParamSpec("partition_by", "columns_multi",
                  "Partition by (optional — leave empty for global %)"),
        ParamSpec("new_name", "text_optional", "New field name (optional)"),
    ], _pct_of_total),
    Operation("rank", "Rank", "Window", "data", [
        ParamSpec("column", "column", "Column to rank"),
        ParamSpec("method", "enum", "Method",
                  options=["dense", "ordinal", "min", "max", "average"], default="dense"),
        ParamSpec("order", "enum", "Order", options=["asc", "desc"], default="asc"),
        ParamSpec("partition_by", "columns_multi",
                  "Partition by (optional)"),
        ParamSpec("new_name", "text_optional", "New field name (optional)"),
    ], _rank),

    Operation("filter_composite", "Composite filter (AND / OR groups)", "Filter", "data", [
        ParamSpec("groups", "condition_groups",
                  "Groups (AND within a group · OR between groups)"),
    ], _filter_composite),

Operation("pivot_wider", "Pivot (long → wide)", "Reshape", "data", [
        ParamSpec("index", "columns_multi", "Index — group key(s) kept as rows"),
        ParamSpec("on", "column", "Expand — values become new columns"),
        ParamSpec("values", "column", "Values — go into cells"),
        ParamSpec("aggregate", "enum", "Aggregation",
                  options=["sum", "mean", "min", "max", "first", "last", "count"],
                  default="sum"),
    ], _pivot_wider),
    Operation("unpivot_longer", "Unpivot (wide → long)", "Reshape", "data", [
        ParamSpec("index", "columns_multi", "Index — columns kept as-is"),
        ParamSpec("on", "columns_multi", "Columns to stack into rows"),
        ParamSpec("variable_name", "text", "New variable column name", default="variable"),
        ParamSpec("value_name", "text", "New value column name", default="value"),
    ], _unpivot_longer),

    Operation("derive_datetime_part", "Create date/time field", "DateTime", "data", [
        ParamSpec("column", "column_temporal", "From field"),
        ParamSpec("part", "enum", "Create",
                  options=["year", "month", "day", "hour", "weekday", "date"],
                  default="year"),
        ParamSpec("new_name", "text", "New field name"),
    ], _derive_datetime_part),
    Operation("date_floor", "Round date down to unit", "DateTime", "data", [
        ParamSpec("column", "column_temporal", "From field"),
        ParamSpec("unit", "enum", "Truncate to",
                  options=["minute", "hour", "day", "week", "month", "quarter", "year"],
                  default="day"),
        ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
    ], _date_floor),
    Operation("date_diff", "Difference between two dates", "DateTime", "data", [
        ParamSpec("left", "column_temporal", "First date"),
        ParamSpec("right", "column_temporal", "Minus date"),
        ParamSpec("unit", "enum", "Unit",
                  options=["seconds", "minutes", "hours", "days"], default="days"),
        ParamSpec("new_name", "text", "New field name"),
    ], _date_diff),
    Operation("date_offset", "Add / subtract time units", "DateTime", "data", [
        ParamSpec("column", "column_temporal", "From field"),
        ParamSpec("amount", "int", "Amount (negative = subtract)", default=1),
        ParamSpec("unit", "enum", "Unit",
                  options=["days", "weeks", "months", "years"], default="days"),
        ParamSpec("new_name", "text", "New field name"),
    ], _date_offset),
    Operation("create_column", "Create column (math / concat)", "Arithmetic", "data", [
        ParamSpec("new_name", "text", "New field name"),
        ParamSpec("inputs", "columns_multi", "Source fields (≥ 2)"),
        ParamSpec("operator", "enum", "Operation",
                  options=["+", "-", "*", "/", "%", "concat"], default="+"),
        ParamSpec("separator", "text_optional", "Separator (concat only)"),
    ], _create_column),
    Operation("str_upper", "UPPERCASE", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
    ], _str_upper),
    Operation("str_lower", "lowercase", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
    ], _str_lower),
    Operation("str_trim", "Trim whitespace", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
    ], _str_trim),
    Operation("str_length", "String length", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("new_name", "text", "New field name"),
    ], _str_length),
    Operation("str_replace", "Find & replace", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("pattern", "text", "Find"),
        ParamSpec("replacement", "text_optional", "Replace with"),
        ParamSpec("mode", "enum", "Match mode",
                  options=["literal", "regex"], default="literal"),
        ParamSpec("new_name", "text_optional", "New field name (blank = in place)"),
    ], _str_replace),
    Operation("str_substring", "Substring (slice)", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("start", "int", "Start index (0-based)", default=0),
        ParamSpec("length", "int", "Length (chars)", default=10),
        ParamSpec("new_name", "text", "New field name"),
    ], _str_substring),
    Operation("str_split", "Split by delimiter", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("delimiter", "text", "Delimiter"),
        ParamSpec("max_splits", "int",
                  "Max splits (0 = list column; N = N columns)", default=0),
        ParamSpec("new_name", "text_optional", "Base name for split columns"),
    ], _str_split),
    Operation("recode_values", "Label values", "Data", "data", [
        ParamSpec("column", "column", "Field"),
        ParamSpec("new_name", "text_optional", "New field name (optional)"),
        ParamSpec("mapping", "mapping_pairs", "Value labels"),
    ], _recode_values),
    Operation("derive_conditional_value", "Create conditional value", "Derive", "data", [
        ParamSpec("new_name", "text", "New field name"),
        ParamSpec("if_column", "column", "If field"),
        ParamSpec(
            "operator", "enum", "Condition",
            options=["=", "!=", ">", ">=", "<", "<="],
            default="=",
        ),
        ParamSpec("compare_to", "enum", "Compare to",
                  options=["value", "column"], default="value"),
        ParamSpec("if_value", "text_optional", "Value"),
        ParamSpec("right_column", "column_optional", "Other field (optional)"),
        ParamSpec("then_value", "text", "Then value"),
        ParamSpec("else_value", "text", "Otherwise value"),
    ], _derive_conditional_value),

    Operation("lag_lead", "Shift rows (lag / lead)", "Window", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("direction", "enum", "Direction",
                  options=["lag", "lead"], default="lag"),
        ParamSpec("n", "int", "Steps", default=1),
        ParamSpec("by", "column_optional", "Partition by (optional)"),
        ParamSpec("new_name", "text", "New field name"),
    ], _lag_lead),
    Operation("cumulative", "Cumulative total", "Window", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("agg", "enum", "Function",
                  options=["sum", "mean", "min", "max"], default="sum"),
        ParamSpec("by", "column_optional", "Partition by (optional)"),
        ParamSpec("new_name", "text", "New field name"),
    ], _cumulative),
    Operation("pct_change", "% change", "Window", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("n", "int", "Periods", default=1),
        ParamSpec("by", "column_optional", "Partition by (optional)"),
        ParamSpec("new_name", "text", "New field name"),
    ], _pct_change),
    Operation("normalize", "Normalize values", "Window", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("method", "enum", "Method",
                  options=["min_max", "z_score"], default="min_max"),
        ParamSpec("by", "column_optional", "Partition by (optional)"),
        ParamSpec("new_name", "text", "New field name"),
    ], _normalize),
    Operation("quantile_bin", "Quantile bins", "Data", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("quantiles", "int", "Quantiles", default=4),
        ParamSpec("labels", "text_optional", "Labels (comma-separated, optional)"),
        ParamSpec("new_name", "text", "New field name"),
    ], _quantile_bin),
    Operation("str_regex_extract", "Regex extract", "Text", "data", [
        ParamSpec("column", "column", "Column"),
        ParamSpec("pattern", "text", "Pattern (regex)"),
        ParamSpec("group", "int", "Capture group", default=0),
        ParamSpec("new_name", "text", "New field name"),
    ], _str_regex_extract),
    Operation("explode", "Explode list column", "Data", "data", [
        ParamSpec("columns", "columns_multi", "List column(s)"),
    ], _explode),

    # ── viz ops are auto-discovered from visual_notebook.viz/ ──────────
    # The catalog scans each module for METADATA + apply and builds
    # Operation entries dynamically. Adding a new chart only requires
    # dropping a new .py file in viz/ — no edits here needed.
    *_build_viz_operations(),

    Operation("view_schema", "Show schema", "View", "view", [], _view_schema),
    Operation("view_row_count", "Show row count", "View", "view", [], _view_row_count),
]


def get_operation(op_id: str) -> Operation:
    for op in OPERATIONS:
        if op.id == op_id:
            return op
    raise KeyError(f"Unknown operation: {op_id!r}")


def operations_catalog() -> list[dict]:
    """Serialise the registry for the API. The frontend builds menus / dialogs
    from this payload, so the format is the contract."""
    out = []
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
    if op.id == "sort_by":
        return f"Sort {params['column']} {params['order']}"
    if op.id == "keep_top_n":
        return f"Keep top {params['n']}"
    if op.id == "drop_column":
        return f"Drop {params['column']}"
    if op.id == "rename_column":
        return f"Rename {params['column']} → {params['new_name']}"
    if op.id == "filter_range":
        if "operator" not in params:
            return f"{params['column']} ∈ [{params['min']}, {params['max']}]"
        op_text = params.get("operator")
        if op_text == "between":
            return f"Keep {params['column']} between {params.get('value')} and {params.get('max_value')}"
        other = (
            params.get("right_column")
            if params.get("compare_to") == "column"
            else params.get("value")
        )
        return f"Keep {params['column']} {op_text} {other}"
    if op.id == "filter_equals":
        return f"{params['column']} = {params['value']!r}"
    if op.id == "filter_in_values":
        vals = params.get("values") or []
        sample = ", ".join(str(v) for v in vals[:3])
        more = f" +{len(vals) - 3}" if len(vals) > 3 else ""
        return f"{params['column']} ∈ {{{sample}{more}}}"
    if op.id == "filter_text_contains":
        return f"{params['column']} contains {params['text']!r}"
    if op.id == "filter_not_null":
        return f"{params['column']} not null"
    if op.id == "filter_null":
        return f"{params['column']} is null"
    if op.id == "drop_rows_any_null":
        cols = params.get("columns") or []
        return (
            f"Drop incomplete rows in {{{', '.join(cols[:3])}{', …' if len(cols) > 3 else ''}}}"
            if cols else "Drop rows with any null"
        )
    if op.id == "keep_rows_any_null":
        cols = params.get("columns") or []
        return (
            f"Keep rows with any null in {{{', '.join(cols[:3])}{', …' if len(cols) > 3 else ''}}}"
            if cols else "Keep rows with any null"
        )
    if op.id == "group_by":
        by_raw = params.get("by")
        by_list = [by_raw] if isinstance(by_raw, str) else list(by_raw or [])
        by_txt = ", ".join(by_list[:3]) + (" …" if len(by_list) > 3 else "")
        aggs = params.get("aggregations") or []
        if aggs:
            parts = []
            for a in aggs[:3]:
                col = a.get("column") or "*"
                parts.append(f"{a.get('agg','?')}({col})")
            tail = " …" if len(aggs) > 3 else ""
            return f"Group by {by_txt} → {', '.join(parts)}{tail}"
        return f"Group by {by_txt} → {params.get('agg','?')}({params.get('target') or '*'})"
    if op.id == "derive_datetime_part":
        return f"Create {params['new_name']} from {params['column']} ({params['part']})"
    if op.id == "create_column":
        cols = params.get("inputs") or []
        opx = params.get("operator", "+")
        sep = f" {opx} ".replace(" concat ", " ‖ ")
        return f"Create {params['new_name']} = {sep.join(cols[:4])}{' …' if len(cols) > 4 else ''}"
    if op.id == "date_floor":
        return f"Floor {params['column']} to {params.get('unit','day')}"
    if op.id == "date_diff":
        return f"{params['new_name']} = {params['left']} − {params['right']} ({params.get('unit','days')})"
    if op.id == "date_offset":
        return f"{params['column']} + {params.get('amount',1)} {params.get('unit','days')}"
    if op.id == "str_upper":
        return f"UPPER({params['column']})"
    if op.id == "str_lower":
        return f"lower({params['column']})"
    if op.id == "str_trim":
        return f"trim({params['column']})"
    if op.id == "str_length":
        return f"length({params['column']})"
    if op.id == "str_replace":
        return f"replace({params['column']}, {params.get('pattern','?')!r})"
    if op.id == "str_substring":
        return f"{params['column']}[{params.get('start',0)}:{params.get('length',10)}]"
    if op.id == "str_split":
        return f"split {params['column']} by {params.get('delimiter','?')!r}"
    if op.id == "cast_column":
        return f"Cast {params['column']} → {params.get('target_dtype','?')}"
    if op.id == "fill_null":
        return f"Fill nulls in {params['column']} ({params.get('strategy','?')})"
    if op.id == "drop_duplicates":
        cols = params.get("columns") or []
        return f"Drop duplicates ({', '.join(cols[:3])}{' …' if len(cols) > 3 else ''})" if cols else "Drop duplicate rows"
    if op.id == "sample_rows":
        m = params.get("method", "count")
        return f"Sample {params.get('n', '?')} rows" if m == "count" else f"Sample {params.get('fraction', '?')} fraction"
    if op.id == "filter_geo_area":
        return f"Area filter on ({params.get('lat_column','?')}, {params.get('lon_column','?')})"
    if op.id == "pivot_wider":
        idx = params.get("index") or []
        idx_txt = ", ".join(idx[:3]) + (" …" if len(idx) > 3 else "")
        return (
            f"Pivot {params.get('values','?')} by {params.get('on','?')} "
            f"(index: {idx_txt}, {params.get('aggregate','sum')})"
        )
    if op.id == "unpivot_longer":
        cols = params.get("on") or []
        cols_txt = ", ".join(cols[:3]) + (" …" if len(cols) > 3 else "")
        return f"Unpivot {{{cols_txt}}} → {params.get('variable_name','variable')}/{params.get('value_name','value')}"
    if op.id == "value_counts":
        return f"Value counts of {params.get('column','?')}"
    if op.id == "summary_stats":
        return "Summary statistics"
    if op.id == "rolling_window":
        return f"Rolling {params.get('agg','mean')}({params.get('column','?')}, window={params.get('window_size','?')})"
    if op.id == "pct_of_total":
        part = params.get("partition_by") or []
        if isinstance(part, str):
            part = [part] if part else []
        part_txt = f" over [{', '.join(part[:3])}]" if part else ""
        return f"% of total of {params.get('column','?')}{part_txt}"
    if op.id == "rank":
        part = params.get("partition_by") or []
        if isinstance(part, str):
            part = [part] if part else []
        part_txt = f" within [{', '.join(part[:3])}]" if part else ""
        return f"Rank {params.get('column','?')} ({params.get('method','dense')}, {params.get('order','asc')}){part_txt}"
    if op.id == "filter_composite":
        groups = params.get("groups") or []
        return f"Composite filter ({len(groups)} group{'s' if len(groups) != 1 else ''})"
    if op.id == "recode_values":
        return f"Label values in {params['column']}"
    if op.id == "derive_conditional_value":
        return f"Create {params['new_name']} from condition"
    if op.id == "lag_lead":
        return f"{params.get('direction','lag')}({params['column']}, {params.get('n',1)}) → {params['new_name']}"
    if op.id == "cumulative":
        return f"Cum{params.get('agg','sum')}({params['column']}) → {params['new_name']}"
    if op.id == "pct_change":
        return f"Δ%({params['column']}) → {params['new_name']}"
    if op.id == "normalize":
        return f"Normalize {params['column']} ({params.get('method','min_max')}) → {params['new_name']}"
    if op.id == "quantile_bin":
        return f"Qcut {params['column']} ({params.get('quantiles',4)} quantiles) → {params['new_name']}"
    if op.id == "str_regex_extract":
        return f"Extract({params['column']}, /{params.get('pattern','?')}/) → {params['new_name']}"
    if op.id == "explode":
        cols = params.get("columns") or []
        cols_txt = ", ".join(cols[:3]) + (" …" if len(cols) > 3 else "")
        return f"Explode {{{cols_txt}}}"
    if op.id == "join_inner":
        return f"Inner join {params.get('secondary_dataset','?')} on {params.get('left_on','?')} = {params.get('right_on','?')}"
    if op.id == "join_left":
        return f"Left join {params.get('secondary_dataset','?')} on {params.get('left_on','?')} = {params.get('right_on','?')}"
    if op.id == "join_outer":
        return f"Outer join {params.get('secondary_dataset','?')} on {params.get('left_on','?')} = {params.get('right_on','?')}"
    if op.id == "join_anti":
        return f"Anti join with {params.get('secondary_dataset','?')} on {params.get('left_on','?')} = {params.get('right_on','?')}"
    if op.id == "union_rows":
        return f"Union with {params.get('secondary_dataset','?')}"
    return op.label
