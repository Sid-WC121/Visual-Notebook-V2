"""History strip — clickable chips from root to current state."""

from __future__ import annotations

from bokeh.layouts import row
from bokeh.models import Button, Div, InlineStyleSheet

from visual_notebook.ui.theme import make_chip_css, make_history_css

_ARROW_CSS = InlineStyleSheet(
    css=":host { display: inline-flex; align-items: center; padding: 0 4px; color: #6a6a78; font-size: 12px; }"
)


def build_history_panel(controller):
    """Returns a Row of chip Buttons separated by arrow Divs.

    Re-renders on every controller emit; the current state's chip is
    styled distinctly via a separate `InlineStyleSheet`.
    """
    container = row(sizing_mode="stretch_width")
    container.stylesheets = [make_history_css()]

    def _render() -> None:
        if controller.history is None:
            container.children = []
            return
        chips: list = []
        lineage = controller.history.lineage()
        for i, state in enumerate(lineage):
            if i > 0:
                chips.append(
                    Div(
                        text="→",
                        stylesheets=[
                            InlineStyleSheet(
                                css=":host{display:inline-flex;align-items:center;"
                                "padding:0 6px;color:#6a6a78;font-size:13px}"
                            )
                        ],
                    )
                )
            is_current = state is controller.history.current
            try:
                count = state.count
                count_str = f"{count:,}"
            except Exception:  # noqa: BLE001
                count_str = "?"
            label = f"{state.description}  ·  {count_str}"
            btn = Button(label=label, stylesheets=[make_chip_css(is_current)])
            btn.on_click(lambda sid=state.id: controller.goto(sid))
            chips.append(btn)
        container.children = chips

    _render()
    controller.subscribe(_render)
    return container
