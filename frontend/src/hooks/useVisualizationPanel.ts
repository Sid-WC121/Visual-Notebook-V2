import { useEffect, useMemo, useCallback } from "react";
import { useSchema } from "@/hooks/api/useSchema";
import { useVizCatalog } from "@/hooks/api/useVizCatalog";
import { toChartType } from "@/constants/charts";
import { useNotebookStore } from "@/store/notebook";
import { useVizStore } from "@/store/viz";
import type { ColumnType, SchemaColumn } from "@/types/schema";

export const TYPE_ORDER: ColumnType[] = ["numeric", "temporal", "categorical", "boolean", "other"];

export function groupColumnsByType(columns: SchemaColumn[]): Map<ColumnType, SchemaColumn[]> {
  const grouped = new Map<ColumnType, SchemaColumn[]>();
  for (const col of columns) {
    const list = grouped.get(col.type as ColumnType) ?? [];
    list.push(col);
    grouped.set(col.type as ColumnType, list);
  }
  return grouped;
}

export function useVisualizationPanel(cellId: string, stateId: string, onClose: () => void) {
  const chartTypeId = useVizStore((s) => s.chartTypeId);
  const setChartTypeId = useVizStore((s) => s.setChartTypeId);
  const slots = useVizStore((s) => s.slots);
  const extras = useVizStore((s) => s.extras);
  const setExtra = useVizStore((s) => s.setExtra);
  const setExtras = useVizStore((s) => s.setExtras);
  const vizCellId = useVizStore((s) => s.vizCellId);
  const setSlot = useVizStore((s) => s.setSlot);

  const appendChartCell = useNotebookStore((s) => s.appendChartCell);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);

  const { data: schema } = useSchema(stateId);
  const { data: catalogData } = useVizCatalog();

  const chartDefs = useMemo(() => catalogData?.charts ?? [], [catalogData]);

  const active = useMemo(() => {
    const def = chartDefs.find((c) => c.id === chartTypeId);
    if (def) return toChartType(def);
    // Fallback default when catalog isn't loaded yet
    const fallback = chartDefs[0];
    return fallback ? toChartType(fallback) : null;
  }, [chartDefs, chartTypeId]);

  useEffect(() => {
    if (!active || active.extras.length === 0) return;
    const next: Record<string, number | string> = {};
    for (const e of active.extras) next[e.name] = e.default ?? "";
    setExtras(next);
  }, [chartTypeId, active, setExtras]);

  const mySlots = useMemo(() => (vizCellId === cellId ? slots : {}), [vizCellId, cellId, slots]);

  const allFilled = useMemo(() => {
    if (!active) return false;
    return active.slots.every((s) => s.optional || !!mySlots[s.name]);
  }, [active, mySlots]);

  const onGenerate = useCallback(async () => {
    if (!allFilled || !active) return;
    const params: Record<string, unknown> = {};
    for (const s of active.slots) {
      if (mySlots[s.name]) params[s.name] = mySlots[s.name]!.column;
    }
    for (const e of active.extras) {
      params[e.name] = extras[e.name] ?? e.default;
    }
    await appendChartCell(cellId, active.id, params);
    if (!useNotebookStore.getState().cascadeError) onClose();
  }, [allFilled, active, mySlots, extras, appendChartCell, cellId, onClose]);

  const makeAssignHandler = useCallback(
    (col: SchemaColumn) => () => {
      if (!active) return;
      const firstEmpty = active.slots.find((s) => {
        const alreadyFilled = !!mySlots[s.name];
        const compatible = s.accepts === "any" || s.accepts === col.type;
        return !alreadyFilled && compatible;
      });
      if (firstEmpty) setSlot(firstEmpty.name, col.name, col.type);
    },
    [active, mySlots, setSlot],
  );

  const groupedColumns = useMemo(
    () => groupColumnsByType(schema?.columns ?? []),
    [schema?.columns],
  );

  return {
    chartTypeId,
    setChartTypeId,
    extras,
    setExtra,
    isCascading,
    cascadeError,
    active,
    allFilled,
    onGenerate,
    makeAssignHandler,
    groupedColumns,
    chartDefs,
  };
}
