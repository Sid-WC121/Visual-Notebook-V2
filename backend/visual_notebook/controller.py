"""Controller — owns one `History` per session.

Pure Python service object: no FastAPI imports. The API layer wraps
this with HTTP-aware dependencies; tests instantiate it directly.
"""

from __future__ import annotations

import io
import json
import os
import uuid
import zipfile
from pathlib import Path
from typing import Any

import polars as pl

from visual_notebook.data.loader import load_from_path, load_from_upload
from visual_notebook.domain.history import History
from visual_notebook.domain.operations import (
    format_description,
    get_operation,
)


class SecondaryDataset:
    """A secondary dataset registered in the session for joins/unions.

    Stored as a `LazyFrame` so it composes cheaply with the primary
    history when joins materialise.
    """

    def __init__(self, name: str, lf: pl.LazyFrame, raw: bytes) -> None:
        self.name = name
        self.lf = lf
        self.raw = raw

    def schema_payload(self) -> list[dict]:
        schema = self.lf.collect_schema()
        return [{"name": c, "dtype": str(dt)} for c, dt in schema.items()]

    def preview_payload(self, n: int = 25) -> dict:
        df = self.lf.head(n).collect()
        rows = []
        for row in df.iter_rows():
            rows.append([_jsonify(v) for v in row])
        return {"columns": list(df.columns), "rows": rows}

    def row_count(self) -> int:
        return int(self.lf.select(pl.len()).collect().item())


class Controller:
    def __init__(self) -> None:
        self.history: History | None = None
        self.dataset_name: str | None = None
        self.raw_dataset: bytes | None = None
        self.dataset_path: str | None = None
        self.last_chart: dict | None = None
        self.last_error: str | None = None
        # Multi-dataset support: secondary datasets keyed by user-visible name.
        self.secondary: dict[str, SecondaryDataset] = {}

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
        self.raw_dataset = content
        self._replace_dataset_path(None)
        self.last_chart = None
        self.last_error = None

    def load_dataset_path(self, filename: str, path: str | Path) -> None:
        try:
            lf = load_from_path(filename, path)
            lf.collect_schema()  # validate schema is readable
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"{type(exc).__name__}: {exc}"
            return
        self.history = History(lf, f"Loaded: {filename}")
        self.dataset_name = filename
        self.raw_dataset = None
        self._replace_dataset_path(str(path))
        self.last_chart = None
        self.last_error = None

    def _replace_dataset_path(self, path: str | None) -> None:
        old_path = self.dataset_path
        self.dataset_path = path
        if old_path and old_path != path:
            try:
                os.unlink(old_path)
            except FileNotFoundError:
                pass

    def reset(self) -> None:
        self.history = None
        self.dataset_name = None
        self.raw_dataset = None
        self._replace_dataset_path(None)
        self.last_chart = None
        self.last_error = None
        self.secondary = {}

    # ---------- Secondary datasets (for joins/unions) ----------

    def load_secondary(self, filename: str, content: bytes) -> SecondaryDataset:
        """Register an extra dataset under a unique name. Used by join ops."""
        lf = load_from_upload(filename, content)
        lf.collect_schema()  # validate

        # Ensure unique name: if collision, suffix with (2), (3)...
        base = filename
        name = base
        i = 2
        while name in self.secondary:
            stem, _, ext = base.rpartition(".")
            name = f"{stem} ({i}).{ext}" if stem else f"{base} ({i})"
            i += 1

        ds = SecondaryDataset(name=name, lf=lf, raw=content)
        self.secondary[name] = ds
        return ds

    def remove_secondary(self, name: str) -> None:
        self.secondary.pop(name, None)

    def get_secondary(self, name: str) -> SecondaryDataset:
        if name not in self.secondary:
            raise KeyError(f"Secondary dataset not found: {name!r}")
        return self.secondary[name]

    def secondary_list_payload(self) -> list[dict]:
        return [
            {
                "name": ds.name,
                "rows": ds.row_count(),
                "columns": ds.schema_payload(),
            }
            for ds in self.secondary.values()
        ]

    def join_compatibility(
        self,
        secondary_name: str,
        left_on: str,
        right_on: str,
        primary_state_id: str | None = None,
    ) -> dict:
        """Inspect the candidate keys before running the join.

        Returns a payload the frontend renders to give the user
        confidence that the join will produce something sensible.
        """
        history = self._require_history()
        primary_lf = history.find(primary_state_id).lf if primary_state_id else history.current.lf
        ds = self.get_secondary(secondary_name)

        p_schema = primary_lf.collect_schema()
        s_schema = ds.lf.collect_schema()

        if left_on not in p_schema:
            raise ValueError(f"Column not found in primary: {left_on!r}")
        if right_on not in s_schema:
            raise ValueError(f"Column not found in secondary: {right_on!r}")

        p_dtype = str(p_schema[left_on])
        s_dtype = str(s_schema[right_on])

        # Sample sets of distinct values (capped, for the UI).
        def _distinct_set(lf: pl.LazyFrame, col: str, cap: int = 5000) -> tuple[set, int]:
            sample = (
                lf.select(pl.col(col).cast(pl.Utf8).alias("__k"))
                  .drop_nulls()
                  .unique()
                  .limit(cap)
                  .collect()
            )
            values = set(sample["__k"].to_list())
            return values, len(values)

        p_set, p_n = _distinct_set(primary_lf, left_on)
        s_set, s_n = _distinct_set(ds.lf, right_on)

        overlap = p_set & s_set
        overlap_n = len(overlap)
        match_rate_left = (overlap_n / p_n) if p_n else 0.0
        match_rate_right = (overlap_n / s_n) if s_n else 0.0

        primary_rows = int(primary_lf.select(pl.len()).collect().item())
        secondary_rows = ds.row_count()

        # Estimate result row count for INNER join via group-count product trick
        # using the small sampled sets only as approximation indicator.
        warnings: list[str] = []
        if p_dtype != s_dtype:
            warnings.append(f"Column types differ ({p_dtype} vs {s_dtype}).")
        if overlap_n == 0:
            warnings.append("No overlapping keys: the inner join would produce 0 rows.")
        if p_n == 0 or s_n == 0:
            warnings.append("One side has no distinct keys (empty or all-null column).")

        # Heuristic: are keys likely unique on the right side?
        unique_right = s_n == secondary_rows
        if not unique_right:
            warnings.append(
                "Right key is not unique — inner/left joins may multiply rows."
            )

        # Distinct count is truncated if it hit the cap; report it.
        truncated = p_n >= 5000 or s_n >= 5000

        return {
            "left_on": left_on,
            "right_on": right_on,
            "primary": {
                "rows": primary_rows,
                "distinct_keys": p_n,
                "null_keys": int(
                    primary_lf.select(pl.col(left_on).is_null().sum()).collect().item()
                ),
                "dtype": p_dtype,
            },
            "secondary": {
                "name": ds.name,
                "rows": secondary_rows,
                "distinct_keys": s_n,
                "null_keys": int(
                    ds.lf.select(pl.col(right_on).is_null().sum()).collect().item()
                ),
                "dtype": s_dtype,
            },
            "overlap": {
                "matching_keys": overlap_n,
                "match_rate_left": round(match_rate_left, 4),
                "match_rate_right": round(match_rate_right, 4),
                "sample": sorted(list(overlap))[:8],
                "truncated": truncated,
            },
            "unique_right": unique_right,
            "warnings": warnings,
            "compatible": overlap_n > 0,
        }

    def _require_history(self) -> History:
        if self.history is None:
            raise RuntimeError("No dataset loaded.")
        return self.history

    def execute(self, op_id: str, params: dict, from_state_id: str | None = None) -> dict[str, Any]:
        """Run an operation. Returns a structured payload describing the result."""
        history = self._require_history()
        if from_state_id is not None:
            history.goto(from_state_id)
        op = get_operation(op_id)
        # Inject the controller so join/union ops can reach secondary datasets.
        # The `__controller__` key is consumed by the op function and never
        # serialised back to the client — it lives only for the duration of the call.
        injected_params = {**params, "__controller__": self} if op.menu == "Join" else params
        try:
            if op.kind == "data":
                state = history.apply(
                    lambda lf: op.apply(lf, injected_params),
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
                spec = op.apply(df, injected_params)
                self.last_chart = spec
                self.last_error = None
                return {"kind": "viz", "spec": spec}
            if op.kind == "view":
                lf = history.current.lf
                payload = op.apply(lf, injected_params)
                self.last_chart = payload
                self.last_error = None
                return {"kind": "view", "payload": payload}
            raise ValueError(f"Unknown op kind: {op.kind!r}")
        except Exception as exc:  # noqa: BLE001
            self.last_error = f"{type(exc).__name__}: {exc}"
            raise

    def goto(self, state_id: str) -> None:
        self._require_history().goto(state_id)

    def branch_from(self, state_id: str, op_id: str, params: dict) -> dict:
        history = self._require_history()
        op = get_operation(op_id)
        if op.kind != "data":
            raise ValueError("Only data ops can branch.")
        injected = {**params, "__controller__": self} if op.menu == "Join" else params
        state = history.branch_from(
            state_id,
            lambda lf: op.apply(lf, injected),
            description=format_description(op, params),
        )
        return {
            "state_id": state.id,
            "description": state.description,
            "count": state.count,
        }

    def _clean_desc(self, text: str) -> str:
        """Utility to turn a description into a filesystem-safe string."""
        import re
        clean = re.sub(r"[^a-zA-Z0-9\s_-]", "", text)
        clean = re.sub(r"[\s_-]+", "_", clean).strip("_")
        return clean or "export"

    def export_csv(self, state_id: str | None = None) -> tuple[bytes, str]:
        """Return CSV bytes and a suggested filename."""
        history = self._require_history()
        state = history.find(state_id) if state_id else history.current
        df = state.lf.collect()
        buf = df.write_csv()

        name = self._clean_desc(state.description)
        return (buf.encode("utf-8") if isinstance(buf, str) else buf), f"{name}.csv"

    def export_all_csv_zip(self, state_ids: list[str]) -> bytes:
        """Create a ZIP containing CSVs for all requested state IDs."""
        history = self._require_history()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for i, sid in enumerate(state_ids):
                state = history.find(sid)
                df = state.lf.collect()
                clean_desc = self._clean_desc(state.description)
                filename = f"{i+1:02d}_{clean_desc}.csv"
                zf.writestr(filename, df.write_csv())
        return buf.getvalue()

    def _cell_source_state_id(self, cell: dict) -> str | None:
        if cell.get("type") == "table":
            return cell.get("stateId")
        if cell.get("type") == "chart":
            return cell.get("sourceStateId")
        return None

    def export_notebook_zip(self, cells: list[dict]) -> bytes:
        """Create a ZIP containing the raw dataset and the cells 'recipe'.

        Recipe versions:
          v1-v2: linear notebook (legacy)
          v3:    linear notebook with chart-driven filter chains
          v4:    whiteboard layout — each cell saves its position and
                 cell-level parentId so the React Flow canvas can be
                 fully restored on import.
        """
        if not self.dataset_name or (self.raw_dataset is None and not self.dataset_path):
            raise ValueError("No dataset loaded to export.")

        simplified_cells = []
        previous_source_state_id: str | None = None
        original_chain_by_state_id: dict[str, list[dict]] = {}
        for index, cell in enumerate(cells):
            cell_type = cell.get("type")
            # Common whiteboard fields: position + cell-level parentId.
            # These are referenced by cell id, NOT by state id — so they
            # need the export to keep the original cell ids intact.
            position = cell.get("position")
            parent_id = cell.get("parentId")
            if cell_type == "table":
                parent_source_state_id = previous_source_state_id if index > 0 else None
                state_id = cell.get("stateId")
                if state_id:
                    try:
                        state = self._require_history().find(state_id)
                        parent_source_state_id = state.parent.id if state.parent else None
                    except KeyError:
                        pass
                op_chain = cell.get("opChain", [])
                parent_chain = original_chain_by_state_id.get(parent_source_state_id or "")
                if parent_chain and op_chain[: len(parent_chain)] == parent_chain:
                    op_chain = op_chain[len(parent_chain):]
                simplified_cells.append(
                    {
                        "type": "table",
                        "id": cell.get("id"),
                        "stateId": state_id,
                        "parentSourceStateId": parent_source_state_id,
                        "parentId": parent_id,
                        "position": position,
                        "opChain": op_chain,
                        "meta": cell.get("meta"),
                    }
                )
                if state_id:
                    original_chain_by_state_id[state_id] = cell.get("opChain", [])
            elif cell_type == "chart":
                simplified_cells.append(
                    {
                        "type": "chart",
                        "id": cell.get("id"),
                        "opId": cell.get("opId"),
                        "opParams": cell.get("opParams"),
                        "sourceStateId": cell.get("sourceStateId"),
                        "parentId": parent_id,
                        "position": position,
                        "timelineRange": cell.get("timelineRange"),
                    }
                )
            previous_source_state_id = self._cell_source_state_id(cell) or previous_source_state_id

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            if self.raw_dataset is not None:
                zf.writestr(self.dataset_name, self.raw_dataset)
            elif self.dataset_path is not None:
                zf.write(self.dataset_path, arcname=self.dataset_name)
            recipe = {
                "version": 4,
                "dataset_filename": self.dataset_name,
                "cells": simplified_cells,
            }
            zf.writestr("notebook.json", json.dumps(recipe))

        return buf.getvalue()

    def import_notebook_zip(self, zip_content: bytes) -> list[dict]:
        """Restore a notebook from a ZIP. Returns the cells to be restored in the frontend.

        Each restored cell carries `position` and `parentId` so the React
        Flow canvas can render the whiteboard layout. For recipe v4 these
        come straight from the file; for v3 and earlier we auto-layout
        cells in a single vertical column.
        """
        buf = io.BytesIO(zip_content)
        with zipfile.ZipFile(buf, "r") as zf:
            names = zf.namelist()
            if "notebook.json" not in names:
                raise ValueError("ZIP is not a valid notebook (missing notebook.json).")

            recipe = json.loads(zf.read("notebook.json"))
            version = recipe.get("version", 1)
            filename = recipe["dataset_filename"]
            if filename not in names:
                raise ValueError(f"ZIP is missing the dataset file: {filename}")

            dataset_bytes = zf.read(filename)
            self.load_dataset(filename, dataset_bytes)

            cells = recipe.get("cells", [])
            if not cells:
                return []

            root_id = self.history.root.id  # type: ignore[union-attr]
            prefix_cache: dict[tuple, str] = {(): root_id}
            old_to_new: dict[str, str] = {}
            previous_source_state_id = root_id
            previous_table_chain: list[dict] = []

            # Grid params must match `frontend/src/store/notebook.ts:GRID`.
            CELL_W = 920 + 20
            CELL_H = 560 + 10

            def _auto_position(index: int) -> dict:
                """Stack cells vertically when the recipe has no positions
                (legacy v1-v3 exports). Cells get a single column at x=0."""
                return {"x": 0, "y": index * CELL_H}

            def _resolve_position(cell: dict, index: int) -> dict:
                pos = cell.get("position")
                if isinstance(pos, dict) and "x" in pos and "y" in pos:
                    return {"x": float(pos["x"]), "y": float(pos["y"])}
                return _auto_position(index)

            restored_cells = []

            for index, cell in enumerate(cells):
                if cell["type"] == "table":
                    op_chain = cell.get("opChain", [])
                    old_id = cell.get("stateId")

                    if not op_chain:
                        last_state_id = root_id
                    elif version >= 3:
                        parent_old_state = cell.get("parentSourceStateId")
                        last_state_id = old_to_new.get(parent_old_state, previous_source_state_id)
                        for op in op_chain:
                            res = self.execute(
                                op["op_id"],
                                op.get("params", {}),
                                from_state_id=last_state_id,
                            )
                            last_state_id = res["state_id"]
                    else:
                        is_absolute_chain = (
                            not previous_table_chain
                            or op_chain[: len(previous_table_chain)] == previous_table_chain
                        )
                        if is_absolute_chain:
                            current_prefix = []
                            last_state_id = root_id
                            for op in op_chain:
                                op_id = op["op_id"]
                                params = op.get("params", {})
                                current_prefix.append((op_id, json.dumps(params, sort_keys=True)))
                                prefix_key = tuple(current_prefix)
                                if prefix_key in prefix_cache:
                                    last_state_id = prefix_cache[prefix_key]
                                else:
                                    res = self.execute(op_id, params, from_state_id=last_state_id)
                                    last_state_id = res["state_id"]
                                    prefix_cache[prefix_key] = last_state_id
                        else:
                            last_state_id = previous_source_state_id
                            for op in op_chain:
                                res = self.execute(
                                    op["op_id"],
                                    op.get("params", {}),
                                    from_state_id=last_state_id,
                                )
                                last_state_id = res["state_id"]

                    if old_id:
                        old_to_new[old_id] = last_state_id
                    previous_source_state_id = last_state_id
                    previous_table_chain = op_chain

                    self.goto(last_state_id)
                    state = self.history.find(last_state_id)

                    restored_cells.append({
                        "id": cell.get("id") or str(uuid.uuid4()),
                        "type": "table",
                        "stateId": last_state_id,
                        "description": state.description,
                        "rowCount": state.count,
                        "lineage": [s.description for s in self.history.lineage()],
                        "opChain": op_chain,
                        "meta": cell.get("meta"),
                        "position": _resolve_position(cell, index),
                        "parentId": cell.get("parentId"),  # cell-level — kept as-is
                    })

                elif cell["type"] == "chart":
                    op_id = cell.get("opId")
                    params = cell.get("opParams")
                    source_state_id = None

                    if version >= 3:
                        old_source = cell.get("sourceStateId")
                        source_state_id = old_to_new.get(old_source, previous_source_state_id)
                    else:
                        old_source = cell.get("sourceStateId")
                        if old_source and old_source in old_to_new:
                            source_state_id = old_to_new[old_source]
                        else:
                            source_state_id = previous_source_state_id

                    if source_state_id and op_id is not None and params is not None:
                        try:
                            res = self.execute(op_id, params, from_state_id=source_state_id)
                            if res["kind"] == "viz":
                                self.goto(source_state_id)
                                lineage = [s.description for s in self.history.lineage()]
                                values = ", ".join(str(v) for v in params.values() if v)
                                step_desc = f"{op_id.replace('viz_', '')}: {values or '—'}"

                                restored_cells.append(
                                    {
                                        "id": cell.get("id") or str(uuid.uuid4()),
                                        "type": "chart",
                                        "opId": op_id,
                                        "opParams": params,
                                        "spec": res["spec"],
                                        "sourceStateId": source_state_id,
                                        "lineage": [*lineage, step_desc],
                                        "timelineRange": cell.get("timelineRange"),
                                        "position": _resolve_position(cell, index),
                                        "parentId": cell.get("parentId"),
                                    }
                                )
                                previous_source_state_id = source_state_id
                        except Exception:  # noqa: BLE001
                            # Keep the cell visible even if regeneration fails
                            # (e.g. the dataset has changed shape between
                            # export and import). The frontend will show an
                            # error placeholder rather than the cell silently
                            # vanishing from the imported notebook.
                            if "spec" in cell:
                                restored_cells.append(cell)
                            else:
                                restored_cells.append(
                                    {
                                        "id": cell.get("id") or str(uuid.uuid4()),
                                        "type": "chart",
                                        "opId": op_id,
                                        "opParams": params,
                                        "spec": {},
                                        "sourceStateId": source_state_id,
                                        "lineage": ["(failed to restore)"],
                                        "timelineRange": cell.get("timelineRange"),
                                        "position": _resolve_position(cell, index),
                                        "parentId": cell.get("parentId"),
                                    }
                                )

            # For legacy notebooks without a `parentId`, build the parent
            # link from the state-tree's natural lineage so the whiteboard
            # at least shows the dependency edges instead of detached nodes.
            if version < 4:
                stateid_to_cellid: dict[str, str] = {}
                for rc in restored_cells:
                    sid = rc.get("stateId") or rc.get("sourceStateId")
                    if sid and sid not in stateid_to_cellid:
                        stateid_to_cellid[sid] = rc["id"]
                for rc in restored_cells:
                    if rc.get("parentId"):
                        continue
                    sid = rc.get("stateId") or rc.get("sourceStateId")
                    if not sid:
                        continue
                    try:
                        st = self.history.find(sid)
                        parent_state = st.parent
                        if parent_state and parent_state.id in stateid_to_cellid:
                            rc["parentId"] = stateid_to_cellid[parent_state.id]
                    except KeyError:
                        pass

            return restored_cells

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
    if isinstance(v, pl.Series):
        return v.to_list()
    return v
