"""Top-level layout assembly.

Both pre-upload and post-upload states are kept permanently in
`root.children` and switched via the `visible` flag. This is critical:
when we previously did `root.children = [pre_state]` then later
`= [post_state]`, the post-state widgets (chart builder, custom menu,
etc.) were *not in the document tree* at the time `DocumentReady` fired,
so the JS couldn't find their root elements and gave up. With both
states permanently mounted, every selector in JS resolves on first try.
"""

from __future__ import annotations

from bokeh.layouts import column, row
from bokeh.models import Button, Div

from visual_notebook.domain.operations import get_operation
from visual_notebook.ui.chart_builder_panel import build_chart_builder_panel
from visual_notebook.ui.column_palette import build_column_palette
from visual_notebook.ui.dialog_builder import build_dialog
from visual_notebook.ui.history_panel import build_history_panel
from visual_notebook.ui.menu_bar import build_menu_bar
from visual_notebook.ui.table_preview import build_table_preview
from visual_notebook.ui.theme import (
    make_body_css,
    make_button_default_css,
    make_header_css,
    make_toast_css,
)
from visual_notebook.ui.upload_panel import build_upload_panel
from visual_notebook.ui.viz_panel import build_viz_panel


def _make_header(meta_text: str = "no dataset loaded") -> Div:
    return Div(
        text=f"""
<div class="vn-header-row">
  <div class="vn-title-block">
    <div class="vn-logo"></div>
    <div class="vn-title">Visual Notebook</div>
  </div>
  <div class="vn-meta">{meta_text}</div>
</div>
""",
        sizing_mode="stretch_width",
        stylesheets=[make_header_css()],
    )


def build_layout(controller, doc):
    """Build the full-page layout for one session."""

    # ── pre-upload state ───────────────────────────────────────────
    pre_header = _make_header("no dataset loaded")
    upload = build_upload_panel(controller, doc)
    pre_state = column(pre_header, upload, sizing_mode="stretch_width")

    # ── post-upload state ──────────────────────────────────────────
    header = _make_header("")
    reset_btn = Button(
        label="Load different file",
        stylesheets=[make_button_default_css()],
        width=180,
    )
    reset_btn.on_click(controller.reset)

    dialog_holder = column(sizing_mode="stretch_width")

    def _open_dialog(op_id: str) -> None:
        if not controller.has_data:
            return  # menu items are visually invisible pre-upload, but guard anyway
        op = get_operation(op_id)
        if not op.params:
            controller.execute(op_id, {})
            return

        def _confirm(params: dict) -> None:
            controller.execute(op_id, params)
            dialog_holder.children = []

        def _cancel() -> None:
            dialog_holder.children = []

        dialog = build_dialog(op, controller.history.current, _confirm, _cancel)
        dialog_holder.children = [dialog]

    menu = build_menu_bar(_open_dialog, doc)
    history = build_history_panel(controller)

    # Error toast — shown when `controller.last_error` is set (e.g. an
    # operation raised). Hidden whenever the error clears.
    error_toast = Div(text="", visible=False, sizing_mode="stretch_width")
    error_toast.stylesheets = [make_toast_css()]

    def _refresh_error() -> None:
        err = controller.last_error
        if err:
            error_toast.text = f"<div class='vn-toast'><span><b>Error:</b> {err}</span></div>"
            error_toast.visible = True
        else:
            error_toast.text = ""
            error_toast.visible = False

    _refresh_error()
    controller.subscribe(_refresh_error)
    palette = build_column_palette(controller, doc)
    chart_builder = build_chart_builder_panel(controller, doc)
    table = build_table_preview(controller)
    viz = build_viz_panel(controller)

    # Top row: palette on the left, chart builder + viz on the right.
    # The table moves to a full-width section below this row.
    main_col = column(
        chart_builder,
        viz,
        sizing_mode="stretch_width",
        width_policy="max",
    )

    body_row = row(
        palette,
        main_col,
        sizing_mode="stretch_width",
    )
    body_row.stylesheets = [make_body_css()]

    bottom_table = row(table, sizing_mode="stretch_width")
    reset_row = row(reset_btn, sizing_mode="stretch_width")

    post_state = column(
        header,
        menu,
        history,
        error_toast,
        dialog_holder,
        body_row,
        bottom_table,
        reset_row,
        sizing_mode="stretch_width",
    )

    # Mount both states up front, hide the inactive one. Don't swap
    # `root.children` — that would unmount widgets and break their JS
    # bindings on subsequent re-mounts.
    pre_state.visible = True
    post_state.visible = False
    root = column(pre_state, post_state, sizing_mode="stretch_width")

    def _render() -> None:
        if controller.has_data:
            ds = controller.dataset_name or "(unknown)"
            try:
                rows = f"{controller.history.current.count:,} rows"
            except Exception:  # noqa: BLE001
                rows = "? rows"
            header.text = f"""
<div class="vn-header-row">
  <div class="vn-title-block">
    <div class="vn-logo"></div>
    <div class="vn-title">Visual Notebook</div>
  </div>
  <div class="vn-meta"><b>{ds}</b> · {rows}</div>
</div>
"""
            pre_state.visible = False
            post_state.visible = True
        else:
            pre_state.visible = True
            post_state.visible = False

    _render()
    controller.subscribe(_render)
    return root
