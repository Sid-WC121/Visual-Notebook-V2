import { useState, useRef, useEffect } from "react";
import { useColumnStats } from "@/hooks/api/useColumnStats";
import type { OperationDef } from "@/types/operations";

function buildInitialValues(op: OperationDef) {
  const init: Record<string, unknown> = {};
  for (const p of op.params) {
    if (p.default !== undefined && p.default !== null) init[p.name] = p.default;
    else if (
      p.kind === "multi_values_from_column" ||
      p.kind === "columns_multi" ||
      p.kind === "columns_numeric_multi"
    )
      init[p.name] = [];
    else init[p.name] = "";
  }
  return init;
}

function isBlank(value: unknown) {
  if (value === undefined || value === null) return true;
  if (typeof value === "string") return value.trim().length === 0;
  if (Array.isArray(value)) return value.length === 0;
  return false;
}

function isFilterRangeValid(values: Record<string, unknown>) {
  if (isBlank(values.column) || isBlank(values.operator) || isBlank(values.compare_to)) return false;
  if (values.compare_to === "column") {
    return values.operator !== "between" && !isBlank(values.right_column);
  }
  if (values.operator === "between") {
    return !isBlank(values.value) && !isBlank(values.max_value);
  }
  return !isBlank(values.value);
}

function isConditionalValueValid(values: Record<string, unknown>) {
  if (
    isBlank(values.new_name) ||
    isBlank(values.if_column) ||
    isBlank(values.operator) ||
    isBlank(values.compare_to) ||
    isBlank(values.then_value) ||
    isBlank(values.else_value)
  ) {
    return false;
  }
  return values.compare_to === "column"
    ? !isBlank(values.right_column)
    : !isBlank(values.if_value);
}

export function useOpForm(op: OperationDef, stateId: string) {
  const [values, setValues] = useState<Record<string, unknown>>(() => buildInitialValues(op));

  const [lastOpId, setLastOpId] = useState(op.id);
  if (op.id !== lastOpId) {
    setLastOpId(op.id);
    setValues(buildInitialValues(op));
  }

  const columnParamName = op.params.find((p) =>
    [
      "column",
      "column_numeric",
      "column_categorical",
      "column_temporal",
      "column_numeric_optional",
      "column_optional",
    ].includes(p.kind),
  )?.name;
  const chosenColumn = (columnParamName ? values[columnParamName] : "") as string;
  const colStats = useColumnStats(chosenColumn || null, stateId, !!chosenColumn);

  const lastColStatsRef = useRef<unknown>(null);
  const lastChosenColumnRef = useRef("");

  useEffect(() => {
    if (colStats.data && colStats.data !== lastColStatsRef.current) {
      const columnChanged = chosenColumn !== lastChosenColumnRef.current;
      lastColStatsRef.current = colStats.data;
      lastChosenColumnRef.current = chosenColumn;

      setValues((prev) => {
        const next = { ...prev };
        let changed = false;
        for (const p of op.params) {
          if (p.depends_on !== columnParamName) continue;
          if (op.id === "filter_range" && (p.name === "min" || p.name === "max")) {
            const currentVal = prev[p.name];
            const isDefault =
              currentVal === "" || currentVal === p.default || currentVal === undefined;

            if (columnChanged || isDefault) {
              const v = p.name === "min" ? colStats.data?.min : colStats.data?.max;
              if (v !== undefined && v !== null && next[p.name] !== v) {
                next[p.name] = v;
                changed = true;
              }
            }
          }
        }
        return changed ? next : prev;
      });
    }
  }, [colStats.data, op.id, op.params, columnParamName, chosenColumn]);

  useEffect(() => {
    if (op.id !== "filter_range") return;
    setValues((prev) => {
      if (prev.compare_to === "column" && prev.operator === "between") {
        return { ...prev, operator: "=" };
      }
      return prev;
    });
  }, [op.id, values.compare_to, values.operator]);

  const isValid = op.params.every((p) => {
    if (op.id === "filter_range") return isFilterRangeValid(values);
    if (op.id === "derive_conditional_value") return isConditionalValueValid(values);
    const val = values[p.name];
    if (p.kind === "columns_numeric_multi") return Array.isArray(val) && val.length > 0;
    if (p.kind.startsWith("column")) {
      if (
        p.kind === "column_numeric_optional" ||
        p.kind === "column_optional" ||
        p.kind === "columns_multi"
      )
        return true;
      return !!val;
    }
    if (p.kind === "text") return typeof val === "string" && val.trim().length > 0;
    if (p.kind === "text_optional") return true;
    if (p.kind === "mapping_pairs") return typeof val === "string" && val.trim().length > 0;
    if (p.kind === "number" || p.kind === "int") return typeof val === "number" && !isNaN(val);
    if (p.kind === "value_from_column" || p.kind === "enum")
      return val !== undefined && val !== null && val !== "";
    return true;
  });

  return { values, setValues, isValid, colStats, columnParamName };
}
