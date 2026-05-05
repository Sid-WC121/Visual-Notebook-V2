"""Generic dialog builder.

One widget per `ParamSpec` plus Cancel/Apply buttons. The mapping from
`ParamSpec.kind` to widget is the only place the UI knows about
parameter shapes.

Dynamic behaviour
-----------------
When an op has a `column*` ParamSpec, picking a column auto-populates
dependent widgets:

  - `value_from_column`        → Select.options ← distinct values of column
  - `multi_values_from_column` → MultiSelect.options ← distinct values
  - For `filter_range` specifically, the `min` and `max` Spinners are
    pre-filled with the column's actual range. This makes the common
    case ("filter price between current min and max") a one-click flow.

A small hint line below the column selector shows live stats (range or
distinct-value count) so the user knows what they're operating on.
"""

from __future__ import annotations

from typing import Any, Callable

from bokeh.layouts import column, row
from bokeh.models import (
    Button,
    Div,
    MultiSelect,
    Select,
    Spinner,
    TextInput,
)

from visual_notebook.data.schema import column_stats, infer_schema
from visual_notebook.data.types import ColumnType
from visual_notebook.domain.history import State
from visual_notebook.domain.operations import Operation, ParamSpec
from visual_notebook.ui.theme import (
    make_button_default_css,
    make_button_primary_css,
    make_dialog_css,
    make_input_css,
)

# Param kinds that *receive* dynamic updates when the chosen column changes.
_DYNAMIC_VALUE_KINDS = {
    "value_from_column",
    "multi_values_from_column",
}


def build_dialog(
    op: Operation,
    state: State,
    on_confirm: Callable[[dict], None],
    on_cancel: Callable[[], None],
):
    """Build the dialog Column for one operation."""
    schema = infer_schema(state.lf)
    widgets: dict[str, Any] = {
        spec.name: _build_widget(spec, schema) for spec in op.params
    }

    # A small hint line under the column field, populated on column change.
    hint = Div(
        text="<div class='vn-dialog-hint'>Pick a column to start.</div>",
        sizing_mode="stretch_width",
    )

    _wire_dynamic(op, state, widgets, hint)

    ok = Button(label="Apply", stylesheets=[make_button_primary_css()], width=110)
    cancel = Button(label="Cancel", stylesheets=[make_button_default_css()], width=110)

    def _collect() -> dict:
        return {name: w.value for name, w in widgets.items()}

    ok.on_click(lambda: on_confirm(_collect()))
    cancel.on_click(lambda: on_cancel())

    title = Div(text=f"<div class='vn-dialog-title'>{op.label}</div>")
    actions = row(cancel, ok)

    body_children: list = [title]
    if widgets:
        # Insert hint right after the first column-* widget (if any).
        column_param = _first_column_param(op)
        if column_param is not None:
            for spec in op.params:
                body_children.append(widgets[spec.name])
                if spec.name == column_param.name:
                    body_children.append(hint)
        else:
            body_children.extend(widgets.values())
    else:
        body_children.append(
            Div(text="<div class='vn-dialog-empty'>No parameters required.</div>")
        )
    body_children.append(actions)

    inner = column(*body_children, sizing_mode="stretch_width")
    inner.stylesheets = [make_dialog_css()]
    return inner


# ── widget construction ────────────────────────────────────────────────

def _build_widget(spec: ParamSpec, schema: dict[str, ColumnType]):
    style = [make_input_css()]
    if spec.kind == "column":
        return Select(title=spec.label, options=list(schema.keys()), stylesheets=style)
    if spec.kind == "column_numeric":
        return Select(
            title=spec.label,
            options=[c for c, t in schema.items() if t == ColumnType.NUMERIC],
            stylesheets=style,
        )
    if spec.kind == "column_categorical":
        return Select(
            title=spec.label,
            options=[
                c for c, t in schema.items()
                if t in (ColumnType.CATEGORICAL, ColumnType.BOOLEAN)
            ],
            stylesheets=style,
        )
    if spec.kind == "column_temporal":
        return Select(
            title=spec.label,
            options=[c for c, t in schema.items() if t == ColumnType.TEMPORAL],
            stylesheets=style,
        )
    if spec.kind == "value_from_column":
        # Empty until the linked column is picked.
        return Select(title=spec.label, options=[], value="", stylesheets=style)
    if spec.kind == "multi_values_from_column":
        return MultiSelect(
            title=spec.label, options=[], value=[], size=8, stylesheets=style
        )
    if spec.kind == "enum":
        return Select(
            title=spec.label,
            options=list(spec.options or []),
            value=str(spec.default) if spec.default is not None else "",
            stylesheets=style,
        )
    if spec.kind == "int":
        return Spinner(
            title=spec.label,
            value=spec.default if spec.default is not None else 0,
            step=1,
            stylesheets=style,
        )
    if spec.kind == "number":
        return Spinner(
            title=spec.label,
            value=spec.default if spec.default is not None else 0.0,
            step=1,
            stylesheets=style,
        )
    if spec.kind == "text":
        return TextInput(
            title=spec.label,
            value=str(spec.default) if spec.default is not None else "",
            stylesheets=style,
        )
    raise NotImplementedError(f"Unsupported ParamSpec kind: {spec.kind!r}")


# ── dynamic wiring ────────────────────────────────────────────────────

def _first_column_param(op: Operation) -> ParamSpec | None:
    for spec in op.params:
        if spec.kind in (
            "column",
            "column_numeric",
            "column_categorical",
            "column_temporal",
        ):
            return spec
    return None


def _wire_dynamic(
    op: Operation, state: State, widgets: dict[str, Any], hint: Div
) -> None:
    """Hook up `column` change → auto-populate dependent widgets + hint."""
    col_spec = _first_column_param(op)
    if col_spec is None:
        return
    col_widget = widgets[col_spec.name]

    def _on_column_change(_attr, _old, new) -> None:
        if not new:
            hint.text = "<div class='vn-dialog-hint'>Pick a column to start.</div>"
            return
        try:
            stats = column_stats(state.lf, new)
        except Exception as exc:  # noqa: BLE001 — column may not exist after schema change
            hint.text = (
                f"<div class='vn-dialog-hint vn-dialog-hint-err'>"
                f"Could not read stats: {exc}</div>"
            )
            return

        # Pre-fill min/max for filter_range.
        if op.id == "filter_range":
            if "min" in widgets and stats.min is not None:
                widgets["min"].value = float(stats.min)
            if "max" in widgets and stats.max is not None:
                widgets["max"].value = float(stats.max)

        # Populate value_from_column / multi_values_from_column.
        for spec in op.params:
            if spec.kind not in _DYNAMIC_VALUE_KINDS:
                continue
            opts = [str(v) for v in (stats.distinct_values or [])]
            w = widgets[spec.name]
            w.options = opts
            if spec.kind == "value_from_column":
                w.value = opts[0] if opts else ""
            else:
                w.value = []

        hint.text = _build_hint(stats)

    col_widget.on_change("value", _on_column_change)


def _build_hint(stats) -> str:
    """Render the stats line for the chosen column."""
    parts: list[str] = []
    type_pill = (
        f"<span class='vn-dialog-pill vn-dialog-pill-{stats.column_type.value}'>"
        f"{stats.column_type.value}</span>"
    )
    parts.append(type_pill)
    if stats.column_type.value in ("numeric", "temporal"):
        if stats.min is not None and stats.max is not None:
            parts.append(
                f"range <code>[{_short(stats.min)}, {_short(stats.max)}]</code>"
            )
    elif stats.column_type.value in ("categorical", "boolean"):
        n = len(stats.distinct_values or ())
        suffix = "+" if stats.distinct_truncated else ""
        parts.append(f"{n}{suffix} distinct value{'' if n == 1 else 's'}")
    if stats.null_count:
        parts.append(f"{stats.null_count:,} null{'' if stats.null_count == 1 else 's'}")
    return f"<div class='vn-dialog-hint'>{' · '.join(parts)}</div>"


def _short(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:.4g}"
    return str(v)
