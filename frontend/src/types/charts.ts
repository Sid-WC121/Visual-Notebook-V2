import { ReactNode } from "react";

export interface FilterOp {
  op_id: string;
  params: Record<string, unknown>;
}

export interface ChartSlot {
  name: string;
  label: string;
  accepts: "numeric" | "categorical" | "temporal" | "boolean" | "any";
  multiple?: boolean;
  optional?: boolean;
}

export interface ChartExtra {
  name: string;
  label: string;
  type?: string;
  default: number | string;
  step?: number;
  min?: number;
  max?: number;
  options?: string[];
}

export interface ChartType {
  id: string;
  label: string;
  description?: string;
  icon: ReactNode;
  slots: ChartSlot[];
  extras: ChartExtra[];
}

// ── viz-catalog types (from /api/viz-catalog) ─────────────────────────

export interface VizSlot {
  name: string;
  label: string;
  accepts: string;
  multiple: boolean;
  optional: boolean;
}

export interface VizExtra {
  name: string;
  label: string;
  type: string;
  default?: number | string;
  options?: string[];
  min?: number;
  max?: number;
  step?: number;
}

export interface VizChartDef {
  id: string;
  label: string;
  description: string;
  category: string;
  tags: string[];
  icon: string;
  slots: VizSlot[];
  extras: VizExtra[];
  supports_filter: boolean;
  filter_hint: string;
}

export interface VizCatalog {
  charts: VizChartDef[];
}
