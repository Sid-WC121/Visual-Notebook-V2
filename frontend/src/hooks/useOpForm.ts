import { useState, useRef, useEffect } from "react";
import { useColumnStats } from "@/hooks/useColumnStats";
import type { OperationDef } from "@/types/operations";

export function useOpForm(op: OperationDef, stateId: string) {
  const [values, setValues] = useState<Record<string, unknown>>(() => {
    const init: Record<string, unknown> = {};
    for (const p of op.params) {
      if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
      else if (p.kind === "multi_values_from_column" || p.kind === "columns_multi")
        init[p.name] = [];
      else init[p.name] = "";
    }
    return init;
  });

  const [lastOpId, setLastOpId] = useState(op.id);
  if (op.id !== lastOpId) {
    setLastOpId(op.id);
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

  const lastColStatsRef = useRef<unknown>(null);
  // Update values when colStats change (e.g. for filter_range)
  useEffect(() => {
    if (colStats.data && colStats.data !== lastColStatsRef.current) {
      lastColStatsRef.current = colStats.data;
      setValues((prev) => {
        const next = { ...prev };
        let changed = false;
        for (const p of op.params) {
          if (p.depends_on !== columnParamName) continue;
          if (op.id === "filter_range" && (p.name === "min" || p.name === "max")) {
            const v = p.name === "min" ? colStats.data?.min : colStats.data?.max;
            if (typeof v === "number" && next[p.name] !== v) {
              next[p.name] = v;
              changed = true;
            } else if (typeof v === "string" && next[p.name] !== parseFloat(v)) {
              next[p.name] = parseFloat(v);
              changed = true;
            }
          }
        }
        return changed ? next : prev;
      });
    }
  }, [colStats.data, op.id, op.params, columnParamName]);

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
