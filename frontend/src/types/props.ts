import type { OperationDef, ParamSpec } from "@/types/operations";
import type { TableCellData, ChartCellData, CellData } from "@/types/notebook";
import type { ColumnType } from "@/types/schema";
import type { MapPayload } from "@/types/execution";
import type ReactECharts from "echarts-for-react";

export interface HeaderProps {
  totalRows?: number;
}

export interface MapCanvasProps {
  payload: MapPayload;
}

export interface RecenterProps {
  center: [number, number];
}

export interface EChartsWrapperProps {
  spec: Record<string, unknown>;
  onEvents: Record<string, (params: unknown) => void>;
  echartsRef: React.Ref<ReactECharts>;
}

export interface CellWrapperProps {
  cell: CellData;
  index: number;
  total: number;
}

export interface TableCellViewProps {
  cell: TableCellData;
  cellIndex: number;
  isRoot: boolean;
}

export interface ChartHeaderProps {
  chartTitle: string;
  lineage: string[];
  filtering: boolean;
  filterHint: string | null;
  onExportPng: () => void;
  onTruncate: () => void;
}

export interface ChartCellViewProps {
  cell: ChartCellData;
  cellIndex: number;
}

export interface OpFormProps {
  op: OperationDef;
  stateId: string;
  onBack: () => void;
  onApply: (values: Record<string, unknown>) => Promise<void>;
  isPending: boolean;
  error: string | null;
}

export interface ManipulationPanelProps {
  cell: TableCellData;
  cellIndex: number;
  onClose: () => void;
}

export interface VisualizationPanelProps {
  cell: TableCellData;
  cellIndex: number;
  onClose: () => void;
}

export interface TablePreviewProps {
  stateId: string;
}

export interface FieldProps {
  spec: ParamSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  schema: { name: string; type: ColumnType }[];
  colStats?: { distinct_values?: unknown[] | null } | null;
}
