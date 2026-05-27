"""Generic table-level operations (Data macro-category).

Things that change the shape of the table without computing new
expressions: sorting, head-N, dropping or renaming columns, type
casting, null filling, duplicate removal, sampling, and value labelling.
"""

from __future__ import annotations

import polars as pl

from visual_notebook.data.types import GEO_LAT_SUFFIX, GEO_LON_SUFFIX

from .._shared import (
    new_column_name,
    parse_for_dtype,
    require_column,
)
from ..base import Operation, ParamSpec


# ---------- Sort / head / drop / rename ----------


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


# ---------- Cast / fill / dedup / sample ----------


_DTYPE_MAP: dict[str, pl.DataType] = {
    "Int64": pl.Int64,
    "Float64": pl.Float64,
    "Utf8": pl.Utf8,
    "Boolean": pl.Boolean,
    "Date": pl.Date,
    "Datetime": pl.Datetime,
}

# Pseudo-dtypes — they ALSO cast to Float64 under the hood, but additionally
# rename the column with the geo suffix so the schema classifier reports it
# as `geo_lat` / `geo_lon` and the map viz picks it up. Keeping these in the
# same Cast dropdown means users find them next to the other type options
# instead of having to discover a separate `mark_as_geo` op.
_GEO_TARGETS: dict[str, str] = {
    "Latitude (geo)": GEO_LAT_SUFFIX,
    "Longitude (geo)": GEO_LON_SUFFIX,
}


def _cast_column(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    target = p.get("target_dtype")

    if target in _GEO_TARGETS:
        suffix = _GEO_TARGETS[target]
        # Drop the other geo suffix first so re-casting lat→lon flips cleanly
        # instead of producing `foo__lat__lon`.
        base = col
        for s in (GEO_LAT_SUFFIX, GEO_LON_SUFFIX):
            if base.endswith(s):
                base = base[: -len(s)]
                break
        new_name = f"{base}{suffix}"
        if new_name == col:
            return lf.with_columns(pl.col(col).cast(pl.Float64, strict=False))
        if new_name in schema:
            raise ValueError(f"Column {new_name!r} already exists — rename it first.")
        return lf.with_columns(
            pl.col(col).cast(pl.Float64, strict=False).alias(new_name),
        ).drop(col)

    if target not in _DTYPE_MAP:
        raise ValueError(f"Unknown target type: {target!r}")
    target_dtype = _DTYPE_MAP[target]
    # strict=False so unparseable values become null instead of raising.
    return lf.with_columns(pl.col(col).cast(target_dtype, strict=False))


def _fill_null(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    strategy = (p.get("strategy") or "constant").strip()
    expr = pl.col(col)
    if strategy == "constant":
        raw = p.get("value")
        if raw is None or (isinstance(raw, str) and raw.strip() == ""):
            raise ValueError("Constant strategy requires a value.")
        value = parse_for_dtype(raw, schema[col])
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
    """Random sample. Polars LazyFrame has no `.sample()`, so we materialise
    once, sample, then re-wrap as a LazyFrame for the rest of the chain."""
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


# ---------- Mark as geographic coordinate ----------


def _mark_as_geo(lf: pl.LazyFrame, p: dict) -> pl.LazyFrame:
    """Tag a numeric column as a geographic latitude / longitude.

    We don't have a native Polars dtype for this, so we encode the
    classification in the column name via a known suffix. The schema
    classifier picks the suffix up and reports the column with the
    `geo_lat` / `geo_lon` column type, which the map viz uses for its
    field selector.

    If the user provides a `new_name`, we respect it (and add the
    suffix). Otherwise we derive a name from the source column,
    collapsing common geo prefixes/suffixes so e.g. tagging `latitude`
    yields `latitude__lat`, not `latitude_thing__lat`.
    """
    schema = lf.collect_schema()
    col = p["column"]
    require_column(schema, col)
    if not schema[col].is_numeric():
        raise ValueError(f"{col!r} must be numeric to mark as a coordinate.")
    kind = (p.get("kind") or "lat").strip().lower()
    if kind not in ("lat", "lon"):
        raise ValueError("kind must be 'lat' or 'lon'.")
    suffix = GEO_LAT_SUFFIX if kind == "lat" else GEO_LON_SUFFIX
    # Idempotent: already tagged with the right suffix.
    if col.endswith(suffix):
        return lf

    custom_name = (p.get("new_name") or "").strip()
    if custom_name:
        base = custom_name
    else:
        base = col
    # Strip any existing geo suffix on the source/custom name so re-tagging
    # doesn't produce `foo__lon__lat`.
    for s in (GEO_LAT_SUFFIX, GEO_LON_SUFFIX):
        if base.endswith(s):
            base = base[: -len(s)]
            break
    new_name = f"{base}{suffix}"
    if new_name != col and new_name in schema:
        raise ValueError(f"Column {new_name!r} already exists — pick another base name.")
    return lf.rename({col: new_name})


# ---------- Recode values (label mapping) ----------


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
    require_column(schema, col)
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


# ---------- Registry entries ----------


OPS: list[Operation] = [
    Operation(
        "sort_by", "Sort by column", "Data", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec("order", "enum", "Order", options=["asc", "desc"]),
        ],
        _sort_by,
        describe=lambda p: f"Sort {p['column']} {p['order']}",
    ),
    Operation(
        "keep_top_n", "Keep top N rows", "Data", "data",
        [ParamSpec("n", "int", "N", default=100)],
        _keep_top_n,
        describe=lambda p: f"Keep top {p['n']}",
    ),
    Operation(
        "drop_column", "Drop column", "Data", "data",
        [ParamSpec("column", "column", "Column")],
        _drop_column,
        describe=lambda p: f"Drop {p['column']}",
    ),
    Operation(
        "rename_column", "Rename column", "Data", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec("new_name", "text", "New name"),
        ],
        _rename_column,
        describe=lambda p: f"Rename {p['column']} → {p['new_name']}",
    ),
    Operation(
        "cast_column", "Cast column type", "Data", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec(
                "target_dtype", "enum", "Target type",
                options=[
                    "Int64", "Float64", "Utf8", "Boolean", "Date", "Datetime",
                    "Latitude (geo)", "Longitude (geo)",
                ],
                default="Utf8",
            ),
        ],
        _cast_column,
        describe=lambda p: f"Cast {p['column']} → {p.get('target_dtype', '?')}",
    ),
    Operation(
        "fill_null", "Fill nulls in column", "Data", "data",
        [
            ParamSpec("column", "column", "Column"),
            ParamSpec(
                "strategy", "enum", "Strategy",
                options=["constant", "mean", "median", "mode", "forward", "backward"],
                default="constant",
            ),
            ParamSpec("value", "text_optional", "Value (constant strategy only)"),
        ],
        _fill_null,
        describe=lambda p: f"Fill nulls in {p['column']} ({p.get('strategy', '?')})",
    ),
    Operation(
        "drop_duplicates", "Drop duplicate rows", "Data", "data",
        [
            ParamSpec(
                "columns", "columns_multi",
                "Subset of columns (optional — leave empty for all)",
            ),
        ],
        _drop_duplicates,
        describe=lambda p: (
            f"Drop duplicates ({', '.join((p.get('columns') or [])[:3])}"
            f"{' …' if len(p.get('columns') or []) > 3 else ''})"
            if p.get('columns')
            else "Drop duplicate rows"
        ),
    ),
    Operation(
        "sample_rows", "Sample random rows", "Data", "data",
        [
            ParamSpec("method", "enum", "Method", options=["count", "fraction"], default="count"),
            ParamSpec("n", "int", "N (count method)", default=100),
            ParamSpec("fraction", "number", "Fraction 0–1 (fraction method)", default=0.1),
            ParamSpec("seed", "int", "Seed (reproducibility)", default=42),
        ],
        _sample_rows,
        describe=lambda p: (
            f"Sample {p.get('n', '?')} rows"
            if (p.get("method") or "count") == "count"
            else f"Sample {p.get('fraction', '?')} fraction"
        ),
    ),
    Operation(
        "recode_values", "Label values", "Data", "data",
        [
            ParamSpec("column", "column", "Field"),
            ParamSpec("new_name", "text_optional", "New field name (optional)"),
            ParamSpec("mapping", "mapping_pairs", "Value labels"),
        ],
        _recode_values,
        describe=lambda p: f"Label values in {p['column']}",
    ),
    Operation(
        "mark_as_geo", "Mark as coordinate (lat / lon)", "Data", "data",
        [
            ParamSpec("column", "column_numeric", "Numeric column"),
            ParamSpec("kind", "enum", "Coordinate", options=["lat", "lon"], default="lat"),
            ParamSpec(
                "new_name", "text_optional",
                "New name (blank = derive from column)",
            ),
        ],
        _mark_as_geo,
        describe=lambda p: f"Mark {p['column']} as {p.get('kind', 'lat')}",
    ),
]
