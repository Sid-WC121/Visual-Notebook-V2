"""Viz layer — pure chart-rendering functions.

Each module exposes `(df: pl.DataFrame, params: dict) -> bokeh Figure | str`.
Must not import from `ui` or `controller`.
"""
