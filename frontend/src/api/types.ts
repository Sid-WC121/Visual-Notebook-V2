// Shared TS types — mirror the Pydantic models on the backend.
// Single source of truth for inter-layer payloads.

export type ColumnType = "numeric" | "categorical" | "temporal" | "boolean" | "other";

export interface SchemaColumn {
  name: string;
  type: ColumnType;
  dtype: string;
}

export interface SchemaResponse {
  columns: SchemaColumn[];
}

export interface PreviewResponse {
  columns: string[];
  rows: unknown[][];
  total: number;
  shown: number;
  offset: number;
}

export interface ColumnStats {
  column: string;
  column_type: ColumnType;
  null_count: number;
  min?: unknown;
  max?: unknown;
  distinct_values?: unknown[] | null;
  distinct_truncated: boolean;
}

export interface ParamSpec {
  name: string;
  kind: string;
  label: string;
  options?: string[] | null;
  default?: unknown;
  depends_on?: string | null;
}

export interface OperationDef {
  id: string;
  label: string;
  menu: "Data" | "Filter" | "Group" | "Visualize" | "View";
  kind: "data" | "viz" | "view";
  params: ParamSpec[];
}

export interface OperationsCatalog {
  operations: OperationDef[];
}

export interface SessionInfo {
  session_id: string;
  has_data: boolean;
  dataset_name: string | null;
  last_error: string | null;
}

export interface UploadResponse {
  session_id: string;
  dataset_name: string;
  rows: number;
}

export interface StateNode {
  id: string;
  description: string;
  count: number;
  parent_id: string | null;
  is_current: boolean;
}

export interface HistoryResponse {
  current_id: string;
  lineage_ids: string[];
  states: StateNode[];
}

export interface ExecuteResponse {
  kind: "data" | "viz" | "view";
  state_id?: string;
  description?: string;
  count?: number;
  spec?: Record<string, unknown>;       // ECharts option for `viz`
  payload?: Record<string, unknown>;    // structured payload for `view`
}

// View payloads — discriminated union by `kind`.
export type ViewPayload =
  | { kind: "schema"; columns: SchemaColumn[] & { nulls?: number; min?: string; max?: string }[] }
  | { kind: "row_count"; count: number };

// Map (returned from viz_map as ECharts spec? no — backend returns it as
// the `spec` field with `kind: 'map'` so the frontend can dispatch on it).
export interface MapPayload {
  kind: "map";
  lat_col?: string;
  lon_col?: string;
  center: [number, number] | null;
  points: [number, number][];
  error?: string;
}

// ── Notebook cell model ───────────────────────────────────────────────

export interface FilterOp {
  op_id: string;
  params: Record<string, unknown>;
}

export interface TableCellData {
  id: string;
  type: "table";
  stateId: string;
  description: string;
  rowCount: number;
  lineage: string[];
  sourceStateId?: string;
  opId?: string;
  opParams?: Record<string, unknown>;
  filterOps?: FilterOp[];
}

export interface ChartCellData {
  id: string;
  type: "chart";
  opId: string;
  spec: Record<string, unknown>;
  sourceStateId: string;
  lineage: string[];
  vizParams?: Record<string, unknown>;
}

export type CellData = TableCellData | ChartCellData;
