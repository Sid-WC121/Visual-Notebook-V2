"""Table preview — custom HTML table over the current state's `LazyFrame`.

Bokeh's `DataTable` (SlickGrid) is hard to restyle reliably across
versions, so we render our own table inside a `Div`. Same shadow root
as the stylesheet so all class selectors resolve cleanly.

Header cells get a coloured type badge matching the palette ('#' for
numeric, 'A' for categorical, '⌚' for temporal, '✓' for boolean).
Cells use right-aligned monospace for numbers, italic muted for nulls,
and a green/pink accent for booleans.
"""

from __future__ import annotations

from datetime import date, datetime, time
from html import escape
from typing import Any

import polars as pl
from bokeh.models import Div

from visual_notebook.data.schema import infer_schema
from visual_notebook.data.types import ColumnType
from visual_notebook.ui.theme import make_table_css

PREVIEW_ROWS = 50

# (badge label, css kind) for each column type — mirrors the palette.
_TYPE_META = {
    ColumnType.NUMERIC:     ("#",  "numeric"),
    ColumnType.CATEGORICAL: ("A",  "categorical"),
    ColumnType.TEMPORAL:    ("⌚",  "temporal"),
    ColumnType.BOOLEAN:     ("✓",  "boolean"),
    ColumnType.OTHER:       ("?",  "other"),
}


def build_table_preview(controller):
    div = Div(text="", sizing_mode="stretch_width")
    div.stylesheets = [make_table_css()]

    def _render() -> None:
        if controller.history is None:
            div.text = (
                '<div class="vn-table-card">'
                '<div class="vn-table-empty">No dataset loaded.</div>'
                '</div>'
            )
            return

        state = controller.history.current
        try:
            df = state.lf.head(PREVIEW_ROWS).collect()
        except Exception as exc:  # noqa: BLE001 — surface to user via toast
            controller.last_error = f"{type(exc).__name__}: {exc}"
            div.text = (
                '<div class="vn-table-card">'
                f'<div class="vn-table-empty">Failed to read preview: {exc}</div>'
                '</div>'
            )
            return

        schema = infer_schema(state.lf)
        try:
            total = state.count
            total_str = f"{total:,}"
        except Exception:  # noqa: BLE001
            total_str = "?"

        div.text = _render_table(df, schema, total_str)

    _render()
    controller.subscribe(_render)
    return div


# ── HTML rendering ─────────────────────────────────────────────────────

def _render_table(
    df: pl.DataFrame, schema: dict[str, ColumnType], total: str
) -> str:
    headers_html = "".join(_render_header(name, schema.get(name, ColumnType.OTHER))
                           for name in df.columns)

    # Materialise rows once via `iter_rows` to avoid per-cell column lookups.
    body_rows: list[str] = []
    types = [schema.get(name, ColumnType.OTHER) for name in df.columns]
    for row in df.iter_rows():
        cells = "".join(_render_cell(v, t) for v, t in zip(row, types))
        body_rows.append(f"<tr>{cells}</tr>")

    shown = len(df)
    return (
        '<div class="vn-table-card">'
        '<div class="vn-table-head">'
        '<div class="vn-table-head-title">Preview</div>'
        '<div class="vn-table-head-meta">'
        f'<span>showing <b>{shown}</b></span>'
        f'<span>of <b>{total}</b></span>'
        f'<span>rows · <b>{len(df.columns)}</b> cols</span>'
        '</div>'
        '</div>'
        '<div class="vn-table-scroll">'
        '<table class="vn-tbl">'
        f'<thead><tr>{headers_html}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        '</table>'
        '</div>'
        '</div>'
    )


def _render_header(name: str, ctype: ColumnType) -> str:
    badge, kind = _TYPE_META.get(ctype, ("?", "other"))
    return (
        '<th>'
        '<span class="vn-th-inner">'
        f'<span class="vn-th-icon vn-th-{kind}">{badge}</span>'
        f'{escape(name)}'
        '</span>'
        '</th>'
    )


def _render_cell(value: Any, ctype: ColumnType) -> str:
    if value is None:
        return '<td class="vn-cell-null">null</td>'
    if ctype == ColumnType.NUMERIC:
        return f'<td class="vn-cell-num">{_fmt_number(value)}</td>'
    if ctype == ColumnType.BOOLEAN:
        cls = "vn-cell-bool-t" if value else "vn-cell-bool-f"
        return f'<td class="{cls}">{str(value).lower()}</td>'
    if ctype == ColumnType.TEMPORAL:
        return f'<td>{escape(_fmt_temporal(value))}</td>'
    return f"<td>{escape(str(value))}</td>"


def _fmt_number(value: Any) -> str:
    if isinstance(value, float):
        # Compact float — keep significant digits, trim trailing zeros.
        s = f"{value:.6g}"
        return s
    return str(value)


def _fmt_temporal(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="seconds")
    if isinstance(value, (date, time)):
        return value.isoformat()
    return str(value)
