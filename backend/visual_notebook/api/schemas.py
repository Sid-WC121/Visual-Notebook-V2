"""Pydantic request / response schemas — the contract shared with the frontend."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SessionInfo(BaseModel):
    session_id: str
    has_data: bool
    dataset_name: str | None = None
    last_error: str | None = None


class UploadResponse(BaseModel):
    session_id: str
    dataset_name: str
    rows: int
    last_error: str | None = None


class SchemaColumn(BaseModel):
    name: str
    type: str
    dtype: str


class SchemaResponse(BaseModel):
    columns: list[SchemaColumn]


class PreviewResponse(BaseModel):
    columns: list[str]
    rows: list[list[Any]]
    total: int
    shown: int
    offset: int = 0


class ColumnStatsResponse(BaseModel):
    column: str
    column_type: str
    null_count: int
    min: Any | None = None
    max: Any | None = None
    distinct_values: list[Any] | None = None
    distinct_truncated: bool = False


class ParamSpecModel(BaseModel):
    name: str
    kind: str
    label: str
    options: list[str] | None = None
    default: Any = None
    depends_on: str | None = None


class OperationModel(BaseModel):
    id: str
    label: str
    menu: str
    kind: str
    params: list[ParamSpecModel]


class OperationsCatalog(BaseModel):
    operations: list[OperationModel]


class ExecuteRequest(BaseModel):
    op_id: str
    params: dict = Field(default_factory=dict)
    from_state_id: str | None = None


class BranchRequest(BaseModel):
    state_id: str
    op_id: str
    params: dict = Field(default_factory=dict)


class GotoRequest(BaseModel):
    state_id: str


class MultiExportRequest(BaseModel):
    state_ids: list[str]


class StateNode(BaseModel):
    id: str
    description: str
    count: int
    parent_id: str | None
    is_current: bool


class NotebookExportRequest(BaseModel):
    cells: list[dict]


class NotebookImportResponse(BaseModel):
    cells: list[dict]
    dataset_name: str
    rows: int


class HistoryResponse(BaseModel):
    current_id: str
    lineage_ids: list[str]
    states: list[StateNode]


class ExecuteResponse(BaseModel):
    """Polymorphic — holds either a new state, a chart, or a view payload."""
    kind: str
    state_id: str | None = None
    description: str | None = None
    count: int | None = None
    spec: dict | None = None
    payload: dict | None = None


class ErrorResponse(BaseModel):
    detail: str


# ---------- Viz catalog ----------


class VizSlotModel(BaseModel):
    name: str
    label: str
    accepts: str
    multiple: bool = False
    optional: bool = False


class VizExtraModel(BaseModel):
    name: str
    label: str
    type: str
    default: Any | None = None
    options: list[str] | None = None
    min: int | float | None = None
    max: int | float | None = None
    step: int | float | None = None


class VizChartModel(BaseModel):
    id: str
    label: str
    description: str
    category: str
    tags: list[str]
    icon: str
    slots: list[VizSlotModel]
    extras: list[VizExtraModel]
    supports_filter: bool = False
    filter_hint: str = ""


class VizCatalogResponse(BaseModel):
    charts: list[VizChartModel]


# ---------- Secondary datasets / Joins ----------


class SecondaryColumnInfo(BaseModel):
    name: str
    dtype: str


class SecondaryDatasetInfo(BaseModel):
    name: str
    rows: int
    columns: list[SecondaryColumnInfo]


class SecondaryDatasetList(BaseModel):
    datasets: list[SecondaryDatasetInfo]


class SecondaryPreviewResponse(BaseModel):
    name: str
    rows: int
    columns: list[SecondaryColumnInfo]
    sample_columns: list[str]
    sample_rows: list[list[Any]]


class JoinCompatRequest(BaseModel):
    secondary_dataset: str
    left_on: str
    right_on: str
    primary_state_id: str | None = None


class JoinCompatPrimary(BaseModel):
    rows: int
    distinct_keys: int
    null_keys: int
    dtype: str


class JoinCompatSecondary(BaseModel):
    name: str
    rows: int
    distinct_keys: int
    null_keys: int
    dtype: str


class JoinCompatOverlap(BaseModel):
    matching_keys: int
    match_rate_left: float
    match_rate_right: float
    sample: list[str]
    truncated: bool


class JoinCompatResponse(BaseModel):
    left_on: str
    right_on: str
    primary: JoinCompatPrimary
    secondary: JoinCompatSecondary
    overlap: JoinCompatOverlap
    unique_right: bool
    warnings: list[str]
    compatible: bool
