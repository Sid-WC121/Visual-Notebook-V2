export interface OpStep {
  op_id: string;
  params: Record<string, unknown>;
}

export interface TimelineRange {
  min: string;
  max: string;
  xCol: string;
}

export interface CellMeta {
  fromChartId?: string;
}

export interface NodePosition {
  x: number;
  y: number;
}

export interface TableCellData {
  id: string;
  type: "table";
  stateId: string;
  description: string;
  rowCount: number;
  lineage: string[];
  opChain: OpStep[];
  meta?: CellMeta;
  position: NodePosition;
  parentId: string | null;
}

export interface ChartCellData {
  id: string;
  type: "chart";
  opId: string;
  opParams: Record<string, unknown>;
  spec: Record<string, unknown>;
  sourceStateId: string;
  lineage: string[];
  timelineRange?: TimelineRange | null;
  position: NodePosition;
  parentId: string | null;
}

export interface TextCellData {
  id: string;
  type: "text";
  content: string;
  width: number;
  height: number;
  position: NodePosition;
  parentId: string | null;
}

export type CellData = TableCellData | ChartCellData | TextCellData;
