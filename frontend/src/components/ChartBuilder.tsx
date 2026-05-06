import { useDroppable } from "@dnd-kit/core";
import clsx from "clsx";
import { useMemo } from "react";

import { useExecute } from "@/api/hooks";
import { CHART_TYPES, type ChartSlot, type ChartType } from "@/lib/chartTypes";
import { useUIStore } from "@/store/ui";

/** A single drop target. Border tints indigo on hover, red on type-mismatch. */
function Slot({ chartId, slot }: { chartId: string; slot: ChartSlot }) {
  const slots = useUIStore((s) => s.slots);
  const clearSlot = useUIStore((s) => s.clearSlot);
  const { setNodeRef, isOver, active } = useDroppable({
    id: `slot:${chartId}:${slot.name}`,
    data: { kind: "slot", slotName: slot.name, accepts: slot.accepts },
  });

  const draggedType = (active?.data.current as { type?: string } | undefined)?.type;
  // `accepts: "any"` means the slot doesn't enforce a type — don't flag
  // any drag as incompatible.
  const incompatible =
    isOver &&
    !!draggedType &&
    slot.accepts !== "any" &&
    draggedType !== slot.accepts;
  const filled = slots[slot.name];

  return (
    <div
      ref={setNodeRef}
      className={clsx(
        "flex-1 min-w-[160px] basis-[180px] rounded-lg border-[1.5px] p-3 transition-colors",
        filled ? "bg-panel2 border-solid border-border2"
               : "bg-panel border-dashed border-border",
        isOver && !incompatible && "border-accent bg-accent50",
        incompatible && "border-danger bg-red-50",
      )}
    >
      <div className="text-[9px] uppercase tracking-[0.9px] text-textmute font-semibold mb-1.5">
        {slot.label}
      </div>
      {filled ? (
        <div className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md
                        text-[12px] text-text font-mono bg-panel border border-border">
          {filled.column}
          <button
            onClick={() => clearSlot(slot.name)}
            className="inline-flex items-center justify-center w-4 h-4 ml-0.5
                       rounded hover:bg-panel3 text-textmute hover:text-text"
            aria-label="clear slot"
          >
            ×
          </button>
        </div>
      ) : (
        <div className="text-[12px] text-textmute italic">
          {incompatible ? "wrong type" : "Drop a column here"}
        </div>
      )}
    </div>
  );
}

/**
 * Chart builder — chart type pills, drop targets, extras inputs,
 * Generate. The button enables only when all slots are filled.
 */
export function ChartBuilder() {
  const chartTypeId = useUIStore((s) => s.chartTypeId);
  const setChartTypeId = useUIStore((s) => s.setChartTypeId);
  const slots = useUIStore((s) => s.slots);
  const extras = useUIStore((s) => s.extras);
  const setExtra = useUIStore((s) => s.setExtra);
  const setExtras = useUIStore((s) => s.setExtras);
  const setCurrentChart = useUIStore((s) => s.setCurrentChart);
  const setError = useUIStore((s) => s.setError);
  const execute = useExecute();

  const active: ChartType =
    CHART_TYPES.find((c) => c.id === chartTypeId) ?? CHART_TYPES[0];

  useMemo(() => {
    if (Object.keys(extras).length > 0) return;
    if (active.extras.length === 0) return;
    const next: Record<string, number> = {};
    for (const e of active.extras) next[e.name] = e.default;
    setExtras(next);
  }, [active, extras, setExtras]);

  const allFilled = active.slots.every((s) => slots[s.name]);

  const onGenerate = () => {
    if (!allFilled) return;
    const params: Record<string, unknown> = {};
    for (const s of active.slots) params[s.name] = slots[s.name]!.column;
    for (const e of active.extras) params[e.name] = extras[e.name] ?? e.default;

    execute.mutate(
      { op_id: active.id, params },
      {
        onSuccess: (data) => {
          if (data.kind === "viz" && data.spec) {
            setCurrentChart(data.spec);
            setError(null);
          }
        },
        onError: (err) => {
          setError((err as Error).message);
          setCurrentChart(null);
        },
      }
    );
  };

  return (
    <section className="bg-panel border border-border rounded-lg m-2 p-3.5 shadow-card">
      <h3 className="text-[10px] uppercase tracking-[1.4px] text-textmute font-semibold mb-2.5">
        Build a chart by dragging columns
      </h3>

      <div className="flex flex-wrap gap-1 mb-3">
        {CHART_TYPES.map((c) => (
          <button
            key={c.id}
            onClick={() => setChartTypeId(c.id)}
            className={clsx(
              "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full",
              "text-[12px] font-medium transition-colors border",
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

      <div className="flex flex-wrap gap-2 mb-2.5">
        {active.slots.map((s) => (
          <Slot key={s.name} chartId={active.id} slot={s} />
        ))}
      </div>

      {active.extras.length > 0 && (
        <div className="flex gap-2.5 items-end mb-2.5 flex-wrap">
          {active.extras.map((e) => (
            <div key={e.name} className="flex flex-col gap-1.5">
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

      <div className="flex gap-2 items-center">
        <button
          onClick={onGenerate}
          disabled={!allFilled || execute.isPending}
          className={clsx(
            "px-4 py-1.5 rounded-md text-[12px] font-medium transition-colors border",
            allFilled
              ? "bg-accent border-accent text-white hover:bg-indigo-700 hover:border-indigo-700"
              : "bg-panel border-border text-textmute cursor-not-allowed"
          )}
        >
          {execute.isPending ? "Generating…" : "Generate"}
        </button>
        <span className="text-[11px] text-textmute">
          Drag a column from the sidebar onto a slot.
        </span>
      </div>
    </section>
  );
}
