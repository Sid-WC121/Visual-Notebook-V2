import { useEffect } from "react";
import { useSchema } from "@/hooks/useSchema";
import type { TableCellData } from "@/types/notebook.types";
import { CHART_TYPES } from "@/constants/charts.constants";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";
import type { ColumnType, SchemaColumn } from "@/types/schema.types";
import { Button } from "@/components/ui/Button";
import { InlineChip } from "./InlineChip";
import { Slot } from "./Slot";

interface VisualizationPanelProps {
  cell: TableCellData;
  cellIndex: number;
  onClose: () => void;
}

export function VisualizationPanel({ cell, cellIndex, onClose }: VisualizationPanelProps) {
  const chartTypeId = useUIStore((s) => s.chartTypeId);
  const setChartTypeId = useUIStore((s) => s.setChartTypeId);
  const slots = useUIStore((s) => s.slots);
  const extras = useUIStore((s) => s.extras);
  const setExtra = useUIStore((s) => s.setExtra);
  const setExtras = useUIStore((s) => s.setExtras);
  const vizCellId = useUIStore((s) => s.vizCellId);

  const appendChartCell = useNotebookStore((s) => s.appendChartCell);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const cascadeError = useNotebookStore((s) => s.cascadeError);
  const { data: schema } = useSchema(cell.stateId);

  const setSlot = useUIStore((s) => s.setSlot);
  const active = CHART_TYPES.find((c) => c.id === chartTypeId) ?? CHART_TYPES[0];

  useEffect(() => {
    if (active.extras.length === 0) return;
    const next: Record<string, number> = {};
    for (const e of active.extras) next[e.name] = e.default;
    setExtras(next);
  }, [chartTypeId, active.extras, setExtras]);

  const mySlots = vizCellId === cell.id ? slots : {};
  const allFilled = active.slots.every((s) => mySlots[s.name]);

  const onGenerate = async () => {
    if (!allFilled) return;
    const params: Record<string, unknown> = {};
    for (const s of active.slots) params[s.name] = mySlots[s.name]!.column;
    for (const e of active.extras) params[e.name] = extras[e.name] ?? e.default;

    await appendChartCell(cellIndex, active.id, params);
    if (!useNotebookStore.getState().cascadeError) onClose();
  };

  const makeAssignHandler = (col: SchemaColumn) => () => {
    const firstEmpty = active.slots.find((s) => {
      const alreadyFilled = !!mySlots[s.name];
      const compatible = s.accepts === "any" || s.accepts === col.type;
      return !alreadyFilled && compatible;
    });
    if (firstEmpty) setSlot(firstEmpty.name, col.name, col.type);
  };

  const TYPE_ORDER: ColumnType[] = ["numeric", "temporal", "categorical", "boolean", "other"];
  const grouped = new Map<ColumnType, SchemaColumn[]>();
  for (const col of schema?.columns ?? []) {
    const list = grouped.get(col.type as ColumnType) ?? [];
    list.push(col);
    grouped.set(col.type as ColumnType, list);
  }

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-wrap gap-1.5">
        {CHART_TYPES.map((c) => (
          <Button
            key={c.id}
            onClick={() => setChartTypeId(c.id)}
            variant={chartTypeId === c.id ? "primary" : "secondary"}
            size="sm"
            className="rounded-full"
          >
            {c.icon}
            {c.label}
          </Button>
        ))}
      </div>

      <div className="flex gap-3">
        <div className="shrink-0 w-[180px]">
          <p className="text-[9px] uppercase tracking-[0.9px] text-textmute font-semibold mb-2">
            Colonne
          </p>
          <div className="flex flex-col gap-1">
            {TYPE_ORDER.map((type) => {
              const cols = grouped.get(type) ?? [];
              if (cols.length === 0) return null;
              return cols.map((col) => (
                <InlineChip
                  key={col.name}
                  column={col}
                  cellId={cell.id}
                  onAssign={makeAssignHandler(col)}
                />
              ));
            })}
          </div>
        </div>

        <div className="flex-1 flex flex-col gap-2">
          <div className="flex flex-wrap gap-2">
            {active.slots.map((s) => (
              <Slot key={s.name} cellId={cell.id} slot={s} />
            ))}
          </div>

          {active.extras.length > 0 && (
            <div className="flex gap-2 items-end flex-wrap">
              {active.extras.map((e) => (
                <div key={e.name} className="flex flex-col gap-1">
                  <label className="text-[9px] uppercase tracking-[0.9px] text-textdim font-semibold">
                    {e.label}
                  </label>
                  <input
                    type="number"
                    value={(extras[e.name] as number) ?? e.default}
                    min={e.min}
                    max={e.max}
                    step={e.step ?? 1}
                    onChange={(ev) => setExtra(e.name, Number(ev.target.value))}
                    className="bg-panel text-text border border-border rounded
                               text-[12px] px-2 py-1 w-20
                               focus:outline-hidden focus:border-accent focus:shadow-glow"
                  />
                </div>
              ))}
            </div>
          )}

          {cascadeError && <p className="text-[11px] text-red-600">{cascadeError}</p>}

          <Button
            onClick={onGenerate}
            disabled={!allFilled}
            isLoading={isCascading}
            variant={allFilled ? "primary" : "secondary"}
            className="self-start"
          >
            {isCascading ? "Generating…" : "Generate"}
          </Button>
        </div>
      </div>
    </div>
  );
}
