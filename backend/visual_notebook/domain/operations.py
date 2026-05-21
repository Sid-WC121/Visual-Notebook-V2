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

from visual_notebook.viz.bar_topn import bar_topn
from visual_notebook.viz.heatmap import heatmap
from visual_notebook.viz.histogram import histogram
from visual_notebook.viz.map import map_payload
from visual_notebook.viz.scatter import scatter
from visual_notebook.viz.timeline import timeline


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


def _derive_difference(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    left = p["left"]
    right = p["right"]
    _require_column(schema, left, "First field")
    _require_column(schema, right, "Second field")
    out = _new_column_name(schema, p, f"{left}_minus_{right}")
    left_dtype = schema[left]
    right_dtype = schema[right]

    if left_dtype.is_temporal() and right_dtype.is_temporal():
        seconds = (pl.col(left) - pl.col(right)).dt.total_seconds()
        unit = p.get("unit") or "seconds"
        if unit == "seconds":
            expr = seconds
        elif unit == "minutes":
            expr = seconds / 60
        elif unit == "hours":
            expr = seconds / 3600
        elif unit == "days":
            expr = seconds / 86400
        else:
            raise ValueError(f"Unknown duration unit: {unit!r}")
        return lf.with_columns(expr.alias(out))

    if left_dtype.is_numeric() and right_dtype.is_numeric():
        return lf.with_columns((pl.col(left) - pl.col(right)).alias(out))

    raise ValueError("Difference needs two number fields or two date/time fields.")


def _derive_sum(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    cols = p.get("columns") or []
    if len(cols) < 2:
        raise ValueError("Pick at least two fields to add.")
    for col in cols:
        _require_column(schema, col)
        if not schema[col].is_numeric():
            raise ValueError(f"Field {col!r} is not numeric.")
    out = _new_column_name(schema, p, "sum")
    return lf.with_columns(pl.sum_horizontal([pl.col(c) for c in cols]).alias(out))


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
    by = p["by"]
    target = (p.get("target") or "").strip() or None
    agg = p["agg"]
    schema = lf.collect_schema()

    if by not in schema:
        raise ValueError(f"Group-by column not found: {by!r}")

    if agg == "count":
        return lf.group_by(by).agg(pl.len().alias("count")).sort(by)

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
        lf.group_by(by)
          .agg(agg_map[agg].alias(f"{target}_{agg}"))
          .sort(by)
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
        ParamSpec("by", "column", "Group by"),
        ParamSpec("target", "column", "Target column"),
        ParamSpec("agg", "enum", "Aggregation",
                  options=["count", "sum", "mean", "min", "max"], default="count"),
    ], _group_by),

    Operation("derive_datetime_part", "Create date/time field", "Derive", "data", [
        ParamSpec("column", "column_temporal", "From field"),
        ParamSpec("part", "enum", "Create",
                  options=["year", "month", "day", "hour", "weekday", "date"],
                  default="year"),
        ParamSpec("new_name", "text", "New field name"),
    ], _derive_datetime_part),
    Operation("derive_difference", "Create difference", "Derive", "data", [
        ParamSpec("left", "column", "First field"),
        ParamSpec("right", "column", "Minus field"),
        ParamSpec("unit", "enum", "Time unit",
                  options=["seconds", "minutes", "hours", "days"], default="hours"),
        ParamSpec("new_name", "text", "New field name"),
    ], _derive_difference),
    Operation("derive_sum", "Create sum", "Derive", "data", [
        ParamSpec("columns", "columns_numeric_multi", "Fields to add"),
        ParamSpec("new_name", "text", "New field name"),
    ], _derive_sum),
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

    Operation("viz_histogram", "Histogram", "Visualize", "viz", [
        ParamSpec("column", "column_numeric", "Column"),
        ParamSpec("bins", "int", "Bins", default=30),
    ], histogram),
    Operation("viz_scatter", "Scatter", "Visualize", "viz", [
        ParamSpec("x", "column_numeric", "X"),
        ParamSpec("y", "column_numeric", "Y"),
    ], scatter),
    Operation("viz_timeline", "Timeline (line)", "Visualize", "viz", [
        ParamSpec("x", "column_temporal", "X (time)"),
        ParamSpec("y", "column_numeric", "Y"),
    ], timeline),
    Operation("viz_bar_topn", "Bar (top N)", "Visualize", "viz", [
        ParamSpec("column", "column_categorical", "Column"),
        ParamSpec("n", "int", "N", default=10),
    ], bar_topn),
    Operation("viz_heatmap", "Heatmap", "Visualize", "viz", [
        ParamSpec("x", "column", "X (any)"),
        ParamSpec("y", "column", "Y (any)"),
        ParamSpec("value", "column_numeric_optional", "Value (optional)"),
        ParamSpec("agg", "enum", "Aggregation",
                  options=["count", "mean", "sum", "min", "max"], default="count"),
        ParamSpec("bins", "int", "Bins (numeric / temporal axes)", default=10),
    ], heatmap),
    Operation("viz_map", "Map (lat / lon)", "Visualize", "viz", [
        ParamSpec("lat", "column_numeric", "Latitude"),
        ParamSpec("lon", "column_numeric", "Longitude"),
    ], map_payload),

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
        return f"Group by {params['by']} → {params['agg']}({params['target']})"
    if op.id == "derive_datetime_part":
        return f"Create {params['new_name']} from {params['column']} ({params['part']})"
    if op.id == "derive_difference":
        return f"Create {params['new_name']} = {params['left']} - {params['right']}"
    if op.id == "derive_sum":
        cols = params.get("columns") or []
        return f"Create {params['new_name']} = {' + '.join(cols[:4])}{' + …' if len(cols) > 4 else ''}"
    if op.id == "recode_values":
        return f"Label values in {params['column']}"
    if op.id == "derive_conditional_value":
        return f"Create {params['new_name']} from condition"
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
