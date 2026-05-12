import { ChartType } from "@/types/charts.types";
import { BarChart3, BarChartHorizontal, ScatterChart, LineChart, Grid3X3, Map } from "lucide-react";
import React from "react";

export const CHART_TYPES: ChartType[] = [
  {
    id: "viz_histogram",
    label: "Histogram",
    icon: React.createElement(BarChart3, { size: 14 }),
    slots: [{ name: "column", label: "Numeric column", accepts: "numeric" }],
    extras: [{ name: "bins", label: "Bins", default: 30, min: 2, max: 200 }],
  },
  {
    id: "viz_scatter",
    label: "Scatter",
    icon: React.createElement(ScatterChart, { size: 14 }),
    slots: [
      { name: "x", label: "X (numeric)", accepts: "numeric" },
      { name: "y", label: "Y (numeric)", accepts: "numeric" },
    ],
    extras: [],
  },
  {
    id: "viz_bar_topn",
    label: "Bar top-N",
    icon: React.createElement(BarChartHorizontal, { size: 14 }),
    slots: [{ name: "column", label: "Categorical column", accepts: "categorical" }],
    extras: [{ name: "n", label: "N", default: 10, min: 3, max: 50 }],
  },
  {
    id: "viz_timeline",
    label: "Timeline",
    icon: React.createElement(LineChart, { size: 14 }),
    slots: [
      { name: "x", label: "X (date/time)", accepts: "temporal" },
      { name: "y", label: "Y (numeric)", accepts: "numeric" },
    ],
    extras: [],
  },
  {
    id: "viz_heatmap",
    label: "Heatmap",
    icon: React.createElement(Grid3X3, { size: 14 }),
    slots: [
      { name: "x", label: "X", accepts: "any" },
      { name: "y", label: "Y", accepts: "any" },
    ],
    extras: [{ name: "bins", label: "Bins (numeric)", default: 10, min: 2, max: 50 }],
  },
  {
    id: "viz_map",
    label: "Map",
    icon: React.createElement(Map, { size: 14 }),
    slots: [
      { name: "lat", label: "Latitude", accepts: "numeric" },
      { name: "lon", label: "Longitude", accepts: "numeric" },
    ],
    extras: [],
  },
];

export const FILTER_HINTS: Record<string, string> = {
  viz_histogram: "Click on a bar to filter by that bin.",
  viz_bar_topn: "Click on a bar to filter by that category.",
  viz_scatter: "Use the rectangle or lasso tool (top right toolbox) to select points and filter.",
  viz_timeline: "Use the slider to select a range, then click Apply.",
  viz_heatmap: "Click on a cell to filter by that combination of values.",
};
