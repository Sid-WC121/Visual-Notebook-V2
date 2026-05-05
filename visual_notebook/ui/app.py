"""Bokeh app entry — `make_session(doc)` runs once per browser tab.

Responsibilities:
  - Apply the dark Bokeh theme to the document.
  - Attach the global CSS sheet (body / scrollbars / custom properties).
  - Build a fresh Controller (no data loaded) and the layout.
  - Drag-and-drop JS is registered inside `build_upload_panel`, which
    needs both the controller (server callback) and the document
    (`DocumentReady` event listener with widget args).
"""

from __future__ import annotations

from visual_notebook.controller import Controller
from visual_notebook.ui.layout import build_layout
from visual_notebook.ui.theme import make_global_css, make_theme


def make_session(doc) -> None:
    """Initialise a session and attach its layout to `doc`."""
    doc.theme = make_theme()
    doc.title = "Visual Notebook"

    controller = Controller()
    layout = build_layout(controller, doc)
    layout.stylesheets = [make_global_css()]

    doc.add_root(layout)
