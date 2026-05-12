import { ReactNode } from "react";

export interface ChartSlot {
  name: string;
  label: string;
  accepts: "numeric" | "categorical" | "temporal" | "boolean" | "any";
}

export interface ChartExtra {
  name: string;
  label: string;
  default: number;
  step?: number;
  min?: number;
  max?: number;
}

export interface ChartType {
  id: string;
  label: string;
  icon: ReactNode;
  slots: ChartSlot[];
  extras: ChartExtra[];
}
