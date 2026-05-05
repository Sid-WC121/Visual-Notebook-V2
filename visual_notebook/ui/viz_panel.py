"""Viz panel — renders the current figure (or HTML for Folium / View ops).

The whole card is `visible=False` until `controller.current_figure` is
set, so the right column doesn't show a big empty placeholder when no
chart has been generated yet.
"""

from __future__ import annotations

from bokeh.layouts import column
from bokeh.models import Div

from visual_notebook.ui.theme import make_section_css


def build_viz_panel(controller):
    title = Div(text="<div class='vn-section-title'>Visualization</div>")
    body = column(sizing_mode="stretch_width")

    box = column(title, body, sizing_mode="stretch_width")
    box.stylesheets = [make_section_css()]
    box.visible = False  # hidden until a chart / view is produced

    def _render() -> None:
        fig = controller.current_figure
        if fig is None:
            box.visible = False
            body.children = []
            return

        box.visible = True
        if isinstance(fig, str):
            # View ops / Folium return HTML strings with their own embedded
            # <style> tag. No fixed height — schema views grow as tall
            # as their card grid needs, Folium maps set their own height
            # via inline CSS in the HTML they return.
            body.children = [
                Div(text=fig, sizing_mode="stretch_width")
            ]
        else:
            body.children = [fig]

    _render()
    controller.subscribe(_render)
    return box
