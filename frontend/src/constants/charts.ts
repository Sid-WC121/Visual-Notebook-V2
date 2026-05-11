import { ChartType } from "@/types/charts";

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
      { name: "x", label: "X", accepts: "any" },
      { name: "y", label: "Y", accepts: "any" },
    ],
    extras: [{ name: "bins", label: "Bins (numeric)", default: 10, min: 2, max: 50 }],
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
