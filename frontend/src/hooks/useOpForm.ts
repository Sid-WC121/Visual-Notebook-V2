import { useState, useRef } from "react";
import { useColumnStats } from "@/hooks/useColumnStats";
import type { OperationDef } from "@/types/operations";

export function useOpForm(op: OperationDef, stateId: string) {
  const [values, setValues] = useState<Record<string, unknown>>({});
  const prevOpIdRef = useRef<string | null>(null);
  const prevColStatsRef = useRef<unknown>(null);

  // Initialize values when op changes
  if (op.id !== prevOpIdRef.current) {
    prevOpIdRef.current = op.id;
    const init: Record<string, unknown> = {};
    for (const p of op.params) {
      if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
      else if (p.kind === "multi_values_from_column" || p.kind === "columns_multi")
        init[p.name] = [];
      else init[p.name] = "";
    }
    setValues(init);
  }

  const columnParamName = op.params.find((p) => p.kind.startsWith("column"))?.name;
  const chosenColumn = (columnParamName ? values[columnParamName] : "") as string;
  const colStats = useColumnStats(chosenColumn || null, stateId, !!chosenColumn);

  // Update values when colStats change (e.g. for filter_range)
  if (colStats.data && colStats.data !== prevColStatsRef.current) {
    prevColStatsRef.current = colStats.data;
    const next = { ...values };
    let changed = false;
    for (const p of op.params) {
      if (p.depends_on !== columnParamName) continue;
      if (op.id === "filter_range" && (p.name === "min" || p.name === "max")) {
        const v = p.name === "min" ? colStats.data.min : colStats.data.max;
        if (typeof v === "number" && next[p.name] !== v) {
          next[p.name] = v;
          changed = true;
        } else if (typeof v === "string" && next[p.name] !== parseFloat(v)) {
          next[p.name] = parseFloat(v);
          changed = true;
        }
      }
    }
    if (changed) setValues(next);
  }

  const isValid = op.params.every((p) => {
    const val = values[p.name];
    if (p.kind.startsWith("column")) {
      if (p.kind === "column_numeric_optional" || p.kind === "columns_multi") return true;
      return !!val;
    }
    if (p.kind === "text") return typeof val === "string" && val.trim().length > 0;
    if (p.kind === "number" || p.kind === "int") return typeof val === "number" && !isNaN(val);
    if (p.kind === "value_from_column" || p.kind === "enum")
      return val !== undefined && val !== null && val !== "";
    return true;
  });

  return { values, setValues, isValid, colStats, columnParamName };
}
