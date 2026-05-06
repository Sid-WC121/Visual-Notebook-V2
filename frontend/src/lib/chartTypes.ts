/** Chart-builder configuration — pills + slot specs. Mirrors the backend
 * `viz_*` operations exactly: changing one of these shapes here without
 * touching the corresponding `Operation` server-side will break the
 * dispatch.  */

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
  icon: string;
  slots: ChartSlot[];
  extras: ChartExtra[];
}

export const CHART_TYPES: ChartType[] = [
  {
    id: "viz_histogram",
    label: "Histogram",
    icon: "▥",
    slots: [{ name: "column", label: "Numeric column", accepts: "numeric" }],
    extras: [{ name: "bins", label: "Bins", default: 30, min: 2, max: 200 }],
  },
  {
    id: "viz_scatter",
    label: "Scatter",
    icon: "⋯",
    slots: [
      { name: "x", label: "X (numeric)", accepts: "numeric" },
      { name: "y", label: "Y (numeric)", accepts: "numeric" },
    ],
    extras: [],
  },
  {
    id: "viz_bar_topn",
    label: "Bar top-N",
    icon: "▮",
    slots: [{ name: "column", label: "Categorical column", accepts: "categorical" }],
    extras: [{ name: "n", label: "N", default: 10, min: 3, max: 50 }],
  },
  {
    id: "viz_timeline",
    label: "Timeline",
    icon: "↗",
    slots: [
      { name: "x", label: "X (date/time)", accepts: "temporal" },
      { name: "y", label: "Y (numeric)", accepts: "numeric" },
    ],
    extras: [],
  },
  {
    id: "viz_heatmap",
    label: "Heatmap",
    icon: "▦",
    slots: [
      { name: "x", label: "X (categorical)", accepts: "categorical" },
      { name: "y", label: "Y (categorical)", accepts: "categorical" },
    ],
    extras: [],
  },
  {
    id: "viz_map",
    label: "Map",
    icon: "◯",
    slots: [
      { name: "lat", label: "Latitude", accepts: "numeric" },
      { name: "lon", label: "Longitude", accepts: "numeric" },
    ],
    extras: [],
  },
];

export const TYPE_COLORS: Record<string, string> = {
  numeric: "bg-accent/15 text-accentl border-accent/25",
  categorical: "bg-success/15 text-emerald-300 border-success/25",
  temporal: "bg-warn/15 text-amber-300 border-warn/25",
  boolean: "bg-pink/15 text-pink-300 border-pink/25",
  other: "bg-border text-textdim border-border2",
};
