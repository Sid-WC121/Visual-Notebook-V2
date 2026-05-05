"""Controller — session state and event hub.

A session starts empty (`history is None`); calling `load_dataset()`
initialises the History from an uploaded file. From then on, `execute`,
`goto`, and `branch_from` mutate the tree. UI panels subscribe to
`emit()` to re-render.
"""

from __future__ import annotations

from typing import Any, Callable

import polars as pl

from visual_notebook.data.loader import load_from_upload
from visual_notebook.domain.history import History
from visual_notebook.domain.operations import (
    format_description,
    get_operation,
)

Listener = Callable[[], None]


class Controller:
    def __init__(self) -> None:
        self.history: History | None = None
        self.dataset_name: str | None = None
        self.current_figure: Any | None = None
        self.last_error: str | None = None
        self._listeners: list[Listener] = []

    # ── observer wiring ────────────────────────────────────────────

    def subscribe(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def emit(self) -> None:
        for fn in self._listeners:
            fn()

    # ── dataset lifecycle ──────────────────────────────────────────

    @property
    def has_data(self) -> bool:
        return self.history is not None

    def load_dataset(self, filename: str, content: bytes) -> None:
        """Load a dataset from an upload and reset the history.

        On parse failure, stores the error message in `last_error` and
        emits without changing the loaded dataset.
        """
        try:
            lf = load_from_upload(filename, content)
            # Trigger a small collect to validate the schema can be read.
            lf.collect_schema()
        except Exception as exc:  # noqa: BLE001 — surface any parser error to UI
            self.last_error = f"{type(exc).__name__}: {exc}"
            self.emit()
            return

        self.history = History(lf, f"Loaded: {filename}")
        self.dataset_name = filename
        self.current_figure = None
        self.last_error = None
        self.emit()

    def reset(self) -> None:
        """Discard the loaded dataset and return to the upload screen."""
        self.history = None
        self.dataset_name = None
        self.current_figure = None
        self.last_error = None
        self.emit()

    # ── operation dispatch ─────────────────────────────────────────

    def _require_history(self) -> History:
        if self.history is None:
            raise RuntimeError("No dataset loaded.")
        return self.history

    def execute(self, op_id: str, params: dict) -> None:
        """Run an operation against the current state."""
        history = self._require_history()
        op = get_operation(op_id)
        try:
            if op.kind == "data":
                history.apply(
                    lambda lf: op.apply(lf, params),
                    description=format_description(op, params),
                )
            elif op.kind == "viz":
                df = history.current.lf.collect()
                self.current_figure = op.apply(df, params)
            elif op.kind == "view":
                # View ops are side-effecting and produce a string/figure
                # in current_figure; they don't mutate history.
                df = history.current.lf
                self.current_figure = op.apply(df, params)
            else:
                raise ValueError(f"Unknown op kind: {op.kind!r}")
            self.last_error = None
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"{type(exc).__name__}: {exc}"
        self.emit()

    def goto(self, state_id: str) -> None:
        self._require_history().goto(state_id)
        self.emit()

    def branch_from(self, state_id: str, op_id: str, params: dict) -> None:
        history = self._require_history()
        op = get_operation(op_id)
        if op.kind != "data":
            raise ValueError("Only data ops can branch.")
        history.branch_from(
            state_id,
            lambda lf: op.apply(lf, params),
            description=format_description(op, params),
        )
        self.emit()

    # ── exports ────────────────────────────────────────────────────

    def export_csv(self) -> bytes:
        """Collect the current state and return it serialised as CSV bytes."""
        history = self._require_history()
        df = history.current.lf.collect()
        buf = df.write_csv()
        return buf.encode("utf-8") if isinstance(buf, str) else buf
