"""Bokeh server entry point.

Run: `bokeh serve --show visual_notebook`

Bokeh executes this module once per session, in a fresh namespace. The
package itself must be importable — install with `pip install -e .`
from the repo root before running.
"""

from bokeh.io import curdoc

from visual_notebook.ui.app import make_session

make_session(curdoc())
