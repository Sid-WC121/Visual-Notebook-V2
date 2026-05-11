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

export type ExecuteKind = "data" | "viz" | "view";

export interface ExecuteResponse {
  kind: ExecuteKind;
  state_id?: string;
  description?: string;
  count?: number;
  spec?: Record<string, unknown>; // ECharts option for `viz`
  payload?: ViewPayload; // structured payload for `view`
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
//
// Each cell remembers the chain of operations that produced it from its
// parent state. When the user inserts a new operation upstream, every
// downstream cell is **rebased** by replaying its `opChain` on the new
// chain. A simple op produces a 1-step chain; a compound (e.g. scatter
// brush filter on x AND y) produces a multi-step chain that's atomic
// from the cell's POV but replayable.

export interface OpStep {
  op_id: string;
  params: Record<string, unknown>;
}

export interface CellMeta {
  /** When set, this cell was produced by an interactive click on the chart
   *  with the given id (histogram bin, bar click, scatter brush, …).
   *  Subsequent clicks on the same chart REPLACE this cell instead of
   *  stacking new filters on top of it. */
  fromChartId?: string;
}

export interface TableCellData {
  id: string;
  type: "table";
  stateId: string;
  description: string;
  rowCount: number;
  lineage: string[];
  /** Ops applied to the parent state to produce this cell. Empty for root. */
  opChain: OpStep[];
  /** Provenance / interactivity hints — used by the cascade logic. */
  meta?: CellMeta;
}

export interface ChartCellData {
  id: string;
  type: "chart";
  /** Viz op id (e.g. `viz_histogram`) — kept top-level for narrowing in UI. */
  opId: string;
  /** Viz params — re-executed after a rebase to refresh the spec. */
  opParams: Record<string, unknown>;
  spec: Record<string, unknown>;
  sourceStateId: string;
  lineage: string[];
}

export type CellData = TableCellData | ChartCellData;
