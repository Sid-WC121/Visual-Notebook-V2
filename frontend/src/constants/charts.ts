import { getVizIcon } from "@/utils/vizIcons";
import type { VizChartDef, ChartType, ChartSlot, ChartExtra } from "@/types/charts";
import React from "react";

/** Convert a backend catalog chart definition into the frontend ChartType shape.
 *  This bridges the API response to the existing UI component props. */
export function toChartType(def: VizChartDef): ChartType {
  const Icon = getVizIcon(def.icon);
  return {
    id: def.id,
    label: def.label,
    description: def.description,
    icon: React.createElement(Icon, { size: 14 }),
    slots: def.slots.map(
      (s): ChartSlot => ({
        name: s.name,
        label: s.label,
        accepts: s.accepts as ChartSlot["accepts"],
        multiple: s.multiple,
        optional: s.optional,
      }),
    ),
    extras: def.extras.map(
      (e): ChartExtra => ({
        name: e.name,
        label: e.label,
        type: e.type,
        default: e.default ?? (e.type === "select" ? "" : 0),
        step: e.step,
        min: e.min,
        max: e.max,
        options: e.options,
      }),
    ),
  };
}

/** Quick-access categories for the catalog browser. */
export const VIZ_CATEGORIES = [
  "all",
  "distribution",
  "temporal",
  "comparison",
  "relationship",
  "hierarchy",
  "flow",
  "spatial",
  "other",
] as const;

export type VizCategory = (typeof VIZ_CATEGORIES)[number];

export const CATEGORY_LABELS: Record<VizCategory, string> = {
  all: "All",
  distribution: "Distribution",
  temporal: "Temporal",
  comparison: "Comparison",
  relationship: "Relationship",
  hierarchy: "Hierarchy",
  flow: "Flow",
  spatial: "Spatial",
  other: "Other",
};
