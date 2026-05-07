"""Controller — owns one `History` per session.

Pure Python service object: no FastAPI imports. The API layer wraps
this with HTTP-aware dependencies; tests instantiate it directly.
"""

from __future__ import annotations

from typing import Any

import polars as pl

from visual_notebook.data.loader import load_from_upload
from visual_notebook.domain.history import History
from visual_notebook.domain.operations import (
    format_description,
    get_operation,
)


class Controller:
    def __init__(self) -> None:
        self.history: History | None = None
        self.dataset_name: str | None = None
        self.last_chart: dict | None = None
        self.last_error: str | None = None

    @property
    def has_data(self) -> bool:
        return self.history is not None

    def load_dataset(self, filename: str, content: bytes) -> None:
        try:
            lf = load_from_upload(filename, content)
            lf.collect_schema()  # validate schema is readable
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"{type(exc).__name__}: {exc}"
            return
        self.history = History(lf, f"Loaded: {filename}")
        self.dataset_name = filename
        self.last_chart = None
        self.last_error = None

    def reset(self) -> None:
        self.history = None
        self.dataset_name = None
        self.last_chart = None
        self.last_error = None

    def _require_history(self) -> History:
        if self.history is None:
            raise RuntimeError("No dataset loaded.")
        return self.history

    # ── operation dispatch ─────────────────────────────────────────

    def execute(self, op_id: str, params: dict, from_state_id: str | None = None) -> dict[str, Any]:
        """Run an operation. Returns a structured payload describing the result."""
        history = self._require_history()
        if from_state_id is not None:
            history.goto(from_state_id)
        op = get_operation(op_id)
        try:
            if op.kind == "data":
                state = history.apply(
                    lambda lf: op.apply(lf, params),
                    description=format_description(op, params),
                )
                self.last_error = None
                return {
                    "kind": "data",
                    "state_id": state.id,
                    "description": state.description,
                    "count": state.count,
                }
            if op.kind == "viz":
                df = history.current.lf.collect()
                spec = op.apply(df, params)
                self.last_chart = spec
                self.last_error = None
                return {"kind": "viz", "spec": spec}
            if op.kind == "view":
                lf = history.current.lf
                payload = op.apply(lf, params)
                self.last_chart = payload
                self.last_error = None
                return {"kind": "view", "payload": payload}
            raise ValueError(f"Unknown op kind: {op.kind!r}")
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"{type(exc).__name__}: {exc}"
            raise

    # ── tree navigation ────────────────────────────────────────────

    def goto(self, state_id: str) -> None:
        self._require_history().goto(state_id)

    def branch_from(self, state_id: str, op_id: str, params: dict) -> dict:
        history = self._require_history()
        op = get_operation(op_id)
        if op.kind != "data":
            raise ValueError("Only data ops can branch.")
        state = history.branch_from(
            state_id,
            lambda lf: op.apply(lf, params),
            description=format_description(op, params),
        )
        return {
            "state_id": state.id,
            "description": state.description,
            "count": state.count,
        }

    # ── exports ────────────────────────────────────────────────────

    def export_csv(self, state_id: str | None = None) -> bytes:
        history = self._require_history()
        lf = history.find(state_id).lf if state_id else history.current.lf
        df = lf.collect()
        buf = df.write_csv()
        return buf.encode("utf-8") if isinstance(buf, str) else buf

    # ── snapshot helpers (consumed by API layer) ───────────────────

    def preview(self, n: int = 50, offset: int = 0, state_id: str | None = None) -> dict:
        """Return a window of rows: `[offset, offset+n)` of the given state (or current)."""
        history = self._require_history()
        offset = max(0, int(offset))
        n = max(1, int(n))
        lf = history.find(state_id).lf if state_id else history.current.lf
        df = lf.slice(offset, n).collect()
        rows = []
        for row in df.iter_rows():
            rows.append([_jsonify(v) for v in row])
        return {"columns": list(df.columns), "rows": rows, "offset": offset}

    def state_row_count(self, state_id: str) -> int:
        return self._require_history().find(state_id).count

    def schema_for(self, state_id: str | None = None):
        history = self._require_history()
        lf = history.find(state_id).lf if state_id else history.current.lf
        return lf

    def column_stats_for(self, column: str, state_id: str | None = None):
        history = self._require_history()
        lf = history.find(state_id).lf if state_id else history.current.lf
        return lf

    def history_payload(self) -> dict:
        history = self._require_history()
        states = []
        for s in history.all_states():
            states.append({
                "id": s.id,
                "description": s.description,
                "count": s.count,
                "parent_id": s.parent.id if s.parent else None,
                "is_current": s is history.current,
            })
        return {
            "current_id": history.current.id,
            "states": states,
            "lineage_ids": [s.id for s in history.lineage()],
        }


def _jsonify(v: Any) -> Any:
    """Polars row values → JSON-safe primitives."""
    from datetime import date, datetime, time
    if v is None:
        return None
    if isinstance(v, (date, datetime, time)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray)):
        return v.decode("utf-8", errors="replace")
    if isinstance(v, pl.Series):  # nested
        return v.to_list()
    return v
