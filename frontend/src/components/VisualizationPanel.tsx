import { useDroppable } from "@dnd-kit/core";
import clsx from "clsx";
import { useEffect } from "react";

import { useExecuteFrom, useSchema } from "@/api/hooks";
import type { ChartCellData, TableCellData } from "@/api/types";
import { CHART_TYPES, type ChartSlot } from "@/lib/chartTypes";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";
import { typeBadge } from "@/lib/format";
import type { ColumnType, SchemaColumn } from "@/api/types";
import { useDraggable } from "@dnd-kit/core";

// ── Inline column chip for dragging ──────────────────────────────────

const ICON_BG: Record<ColumnType, string> = {
  numeric: "bg-indigo-50 text-indigo-700",
  categorical: "bg-emerald-50 text-emerald-700",
  temporal: "bg-amber-50 text-amber-700",
  boolean: "bg-pink-50 text-pink-700",
  other: "bg-panel3 text-textdim",
};

function InlineChip({
  column,
  cellId,
  onAssign,
}: {
  column: SchemaColumn;
  cellId: string;
  onAssign?: () => void;
}) {
  const { attributes, listeners, setNodeRef, isDragging } = useDraggable({
    id: `vp-chip:${cellId}:${column.name}`,
    data: { kind: "column", column: column.name, type: column.type },
  });

  return (
    <div
      ref={setNodeRef}
      {...listeners}
      {...attributes}
      onClick={onAssign}
      className={clsx(
        "inline-flex items-center gap-1.5 px-2 py-1",
        "bg-panel border border-border rounded text-[11px] text-text font-mono",
        "cursor-grab active:cursor-grabbing select-none",
        "hover:bg-panel2 hover:border-border2 transition-colors",
        isDragging && "opacity-40"
      )}
    >
      <span
        className={clsx(
          "inline-flex items-center justify-center w-[16px] h-[16px]",
          "rounded text-[9px] font-bold flex-shrink-0",
          ICON_BG[column.type]
        )}
      >
        {typeBadge(column.type)}
      </span>
      {column.name}
    </div>
  );
}

// ── Slot drop target ──────────────────────────────────────────────────

function Slot({ cellId, slot }: { cellId: string; slot: ChartSlot }) {
  const slots = useUIStore((s) => s.slots);
  const clearSlot = useUIStore((s) => s.clearSlot);
  const vizCellId = useUIStore((s) => s.vizCellId);

  const { setNodeRef, isOver, active } = useDroppable({
    id: `vp-slot:${cellId}:${slot.name}`,
    data: { kind: "vp-slot", cellId, slotName: slot.name, accepts: slot.accepts },
  });

  const draggedType = (active?.data.current as { type?: string } | undefined)?.type;
  const incompatible =
    isOver && !!draggedType && slot.accepts !== "any" && draggedType !== slot.accepts;

  const filled = vizCellId === cellId ? slots[slot.name] : undefined;

  return (
    <div
      ref={setNodeRef}
      className={clsx(
        "flex-1 min-w-[140px] rounded-lg border-[1.5px] p-2.5 transition-colors",
        filled ? "bg-panel2 border-solid border-border2"
               : "bg-panel border-dashed border-border",
        isOver && !incompatible && "border-accent bg-accent50",
        incompatible && "border-danger bg-red-50"
      )}
    >
      <div className="text-[9px] uppercase tracking-[0.9px] text-textmute font-semibold mb-1">
        {slot.label}
      </div>
      {filled ? (
        <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded
                        text-[11px] text-text font-mono bg-panel border border-border">
          {filled.column}
          <button
            onClick={() => clearSlot(slot.name)}
            className="inline-flex items-center justify-center w-3.5 h-3.5 ml-0.5
                       rounded hover:bg-panel3 text-textmute hover:text-text text-[10px]"
            aria-label="clear"
          >
            ×
          </button>
        </div>
      ) : (
        <div className="text-[11px] text-textmute italic">
          {incompatible ? "wrong type" : "Drop here"}
        </div>
      )}
    </div>
  );
}

// ── Main component ────────────────────────────────────────────────────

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

  const appendCell = useNotebookStore((s) => s.appendCellAfterIndex);
  const executeFrom = useExecuteFrom();
  const { data: schema } = useSchema(cell.stateId);

  const setSlot = useUIStore((s) => s.setSlot);
  const active = CHART_TYPES.find((c) => c.id === chartTypeId) ?? CHART_TYPES[0];

  // Initialize extras when chart type changes
  useEffect(() => {
    if (active.extras.length === 0) return;
    const next: Record<string, number> = {};
    for (const e of active.extras) next[e.name] = e.default;
    setExtras(next);
  }, [chartTypeId]); // eslint-disable-line react-hooks/exhaustive-deps

  const mySlots = vizCellId === cell.id ? slots : {};
  const allFilled = active.slots.every((s) => mySlots[s.name]);

  const onGenerate = () => {
    if (!allFilled) return;
    const params: Record<string, unknown> = {};
    for (const s of active.slots) params[s.name] = mySlots[s.name]!.column;
    for (const e of active.extras) params[e.name] = extras[e.name] ?? e.default;

    executeFrom.mutate(
      { op_id: active.id, params, from_state_id: cell.stateId },
      {
        onSuccess: (data) => {
          if (data.kind === "viz" && data.spec) {
            const vizDesc = `${active.label}: ${Object.values(params).filter(Boolean).join(", ")}`;
            const newCell: ChartCellData = {
              id: crypto.randomUUID(),
              type: "chart",
              opId: active.id,
              spec: data.spec,
              sourceStateId: cell.stateId,
              lineage: [...cell.lineage, vizDesc],
              vizParams: params,
            };
            appendCell(cellIndex, newCell);
            onClose();
          }
        },
      }
    );
  };

  // Click-to-assign: fill the first empty slot that accepts this column type
  const makeAssignHandler = (col: SchemaColumn) => () => {
    const firstEmpty = active.slots.find((s) => {
      const alreadyFilled = !!mySlots[s.name];
      const compatible = s.accepts === "any" || s.accepts === col.type;
      return !alreadyFilled && compatible;
    });
    if (firstEmpty) setSlot(firstEmpty.name, col.name, col.type);
  };

  // Group columns by type for the inline palette
  const TYPE_ORDER: ColumnType[] = ["numeric", "temporal", "categorical", "boolean", "other"];
  type ColumnType = "numeric" | "temporal" | "categorical" | "boolean" | "other";
  const grouped = new Map<ColumnType, SchemaColumn[]>();
  for (const col of schema?.columns ?? []) {
    const list = grouped.get(col.type as ColumnType) ?? [];
    list.push(col);
    grouped.set(col.type as ColumnType, list);
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Chart type pills */}
      <div className="flex flex-wrap gap-1.5">
        {CHART_TYPES.filter(c => c.id !== "viz_map").map((c) => (
          <button
            key={c.id}
            onClick={() => setChartTypeId(c.id)}
            className={clsx(
              "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full",
              "text-[11px] font-medium transition-colors border",
              chartTypeId === c.id
                ? "bg-accent border-accent text-white"
                : "bg-panel border-border text-text hover:bg-panel2 hover:border-border2"
            )}
          >
            <span>{c.icon}</span>
            {c.label}
          </button>
        ))}
      </div>

      <div className="flex gap-3">
        {/* Inline column palette */}
        <div className="flex-shrink-0 w-[180px]">
          <p className="text-[9px] uppercase tracking-[0.9px] text-textmute font-semibold mb-2">
            Colonne
          </p>
          <div className="flex flex-col gap-1">
            {TYPE_ORDER.map((type) => {
              const cols = grouped.get(type) ?? [];
              if (cols.length === 0) return null;
              return cols.map((col) => (
                <InlineChip key={col.name} column={col} cellId={cell.id} onAssign={makeAssignHandler(col)} />
              ));
            })}
          </div>
        </div>

        {/* Slots + extras */}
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
                               focus:outline-none focus:border-accent focus:shadow-glow"
                  />
                </div>
              ))}
            </div>
          )}

          {executeFrom.error && (
            <p className="text-[11px] text-red-600">
              {(executeFrom.error as Error).message}
            </p>
          )}

          <button
            onClick={onGenerate}
            disabled={!allFilled || executeFrom.isPending}
            className={clsx(
              "self-start px-4 py-1.5 rounded-md text-[12px] font-medium transition-colors border",
              allFilled
                ? "bg-accent border-accent text-white hover:bg-indigo-700 hover:border-indigo-700"
                : "bg-panel border-border text-textmute cursor-not-allowed"
            )}
          >
            {executeFrom.isPending ? "Generando…" : "Genera"}
          </button>
        </div>
      </div>
    </div>
  );
}
