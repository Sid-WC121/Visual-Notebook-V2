import { useDroppable } from "@dnd-kit/core";
import clsx from "clsx";
import { useMemo } from "react";

import { useExecute } from "@/api/hooks";
import { CHART_TYPES, type ChartSlot, type ChartType } from "@/lib/chartTypes";
import { useUIStore } from "@/store/ui";

/** A single drop target — `useDroppable` wires it into the DnD context. */
function Slot({ chartId, slot }: { chartId: string; slot: ChartSlot }) {
  const slots = useUIStore((s) => s.slots);
  const clearSlot = useUIStore((s) => s.clearSlot);
  const { setNodeRef, isOver, active } = useDroppable({
    id: `slot:${chartId}:${slot.name}`,
    data: { kind: "slot", slotName: slot.name, accepts: slot.accepts },
  });

  // Type compatibility for the visual feedback.
  const draggedType = (active?.data.current as { type?: string } | undefined)?.type;
  const incompatible = isOver && draggedType && draggedType !== slot.accepts;

  const filled = slots[slot.name];

  return (
    <div
      ref={setNodeRef}
      className={clsx(
        "flex-1 min-w-[160px] basis-[180px] rounded-lg border-[1.5px] p-3 transition-all",
        filled ? "bg-panel2 border-solid border-border2"
               : "bg-bg border-dashed border-border",
        isOver && !incompatible && "border-accent bg-accent/[0.07]",
        incompatible && "border-danger bg-danger/[0.06]",
      )}
    >
      <div className="text-[9px] uppercase tracking-[0.9px] text-textmute font-semibold mb-1.5">
        {slot.label}
      </div>
      {filled ? (
        <div className="inline-flex items-center gap-1.5 px-2.5 py-1
                        rounded-md text-[12px] text-text font-mono
                        bg-gradient-to-b from-border to-panel3 border border-border2">
          {filled.column}
          <button
            onClick={() => clearSlot(slot.name)}
            className="inline-flex items-center justify-center w-4 h-4 ml-0.5
                       rounded hover:bg-border2 text-textmute hover:text-white"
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
 * Chart builder card — pills, drop targets, extras, Generate.
 *
 * The button is enabled only when every slot of the active chart has
 * a column. On click, it composes `params` (slots + extras) and calls
 * `useExecute()`; the resulting chart spec is stored in the UI store
 * for `<ChartCanvas>` to render.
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

  // Initialise extras with their defaults whenever the chart type changes
  // and `extras` is empty (which `setChartTypeId` ensures).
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
    <section className="bg-panel border border-border rounded-[10px] m-2 p-3.5
                        shadow-card">
      <h3 className="text-[10px] uppercase tracking-[1.4px] text-textmute font-semibold mb-2.5">
        Build a chart by dragging columns
      </h3>

      {/* chart type pills */}
      <div className="flex flex-wrap gap-1 mb-3">
        {CHART_TYPES.map((c) => (
          <button
            key={c.id}
            onClick={() => setChartTypeId(c.id)}
            className={clsx(
              "inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full",
              "text-[12px] font-medium transition-colors border",
              chartTypeId === c.id
                ? "bg-gradient-to-b from-accent to-[#4f46e5] border-[#4f46e5] text-white shadow-glow"
                : "bg-panel2 border-border text-textd hover:bg-panel3 hover:border-border2"
            )}
          >
            <span>{c.icon}</span>
            {c.label}
          </button>
        ))}
      </div>

      {/* slots */}
      <div className="flex flex-wrap gap-2 mb-2.5">
        {active.slots.map((s) => (
          <Slot key={s.name} chartId={active.id} slot={s} />
        ))}
      </div>

      {/* extras */}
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
                className="bg-bg text-text border border-border rounded
                           text-[12px] px-2 py-1 w-20
                           focus:outline-none focus:border-accent focus:shadow-glow"
              />
            </div>
          ))}
        </div>
      )}

      {/* actions */}
      <div className="flex gap-2 items-center">
        <button
          onClick={onGenerate}
          disabled={!allFilled || execute.isPending}
          className={clsx(
            "px-4 py-1.5 rounded-md text-[12px] font-medium",
            "border transition-all",
            allFilled
              ? "bg-gradient-to-b from-accent to-[#4f46e5] border-[#4f46e5] text-white shadow-[0_2px_8px_rgba(99,102,241,0.25)] hover:from-[#6d70f3] hover:to-[#5953e8]"
              : "bg-panel2 border-border text-textmute cursor-not-allowed opacity-50"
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
