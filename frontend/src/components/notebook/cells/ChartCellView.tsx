import ReactECharts from "echarts-for-react";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ChartCellData } from "@/types/notebook";
import type { MapPayload } from "@/types/execution";
import { useNotebookStore } from "@/store/notebook";
import { MapCanvas } from "@/components/notebook/charts/MapCanvas";
import { ChartHeader } from "@/components/notebook/charts/ChartHeader";
import { EChartsWrapper } from "@/components/notebook/charts/EChartsWrapper";
import {
  FilterOp,
  buildInteractiveSpec,
  buildEventHandlers,
} from "@/components/notebook/charts/lib/chartInteractivity";

interface ChartCellViewProps {
  cell: ChartCellData;
  cellIndex: number;
}

export function ChartCellView({ cell, cellIndex }: ChartCellViewProps) {
  const echartsRef = useRef<ReactECharts>(null);
  const applyChainAfterChart = useNotebookStore((s) => s.applyChainAfterChart);
  const isCascading = useNotebookStore((s) => s.isCascading);
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);
  const [filterHint, setFilterHint] = useState<string | null>(null);
  const [timelineRange, setTimelineRange] = useState<{
    min: string;
    max: string;
    xCol: string;
  } | null>(null);

  const applyFilter = useCallback(
    async (ops: FilterOp[]) => {
      setFilterHint(null);
      await applyChainAfterChart(cellIndex, cell.id, ops);
    },
    [applyChainAfterChart, cellIndex, cell.id],
  );

  const filtering = isCascading;

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  useEffect(() => {
    if (cell.opId !== "viz_timeline" || !timelineRange || filtering) return;
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      applyFilter([
        {
          op_id: "filter_range",
          params: { column: timelineRange.xCol, min: timelineRange.min, max: timelineRange.max },
        },
      ]);
    }, 700);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [timelineRange]);

  const spec = buildInteractiveSpec(cell.opId, cell.spec);

  const baseEvents = buildEventHandlers(
    cell.opId,
    cell.spec,
    applyFilter,
    setFilterHint,
    setTimelineRange,
  );
  const onEvents =
    cell.opId === "viz_timeline"
      ? {
          ...baseEvents,
          datazoom: (params: unknown) => {
            const p = params as {
              startValue?: unknown;
              endValue?: unknown;
              batch?: { startValue?: unknown; endValue?: unknown }[];
            };
            const xCol = cell.spec._x as string | undefined;
            if (!xCol) return;

            const raw = p.batch?.[0] ?? p;
            let sv = raw.startValue;
            let ev = raw.endValue;

            if (sv === undefined || ev === undefined) {
              const opt = echartsRef.current?.getEchartsInstance()?.getOption() as
                | { dataZoom?: { startValue?: unknown; endValue?: unknown }[] }
                | undefined;
              sv = opt?.dataZoom?.[0]?.startValue;
              ev = opt?.dataZoom?.[0]?.endValue;
            }

            if (sv === undefined || ev === undefined) return;
            const toDate = (v: unknown) =>
              typeof v === "number" ? new Date(v).toISOString().split("T")[0] : String(v);
            const min = toDate(sv);
            const max = toDate(ev);
            setFilterHint(`${xCol}: ${min} → ${max}`);
            setTimelineRange({ min, max, xCol });
          },
        }
      : baseEvents;

  const chartTitle = (cell.spec?.title as { text?: string } | undefined)?.text ?? "Chart";

  const exportPng = () => {
    const instance = echartsRef.current?.getEchartsInstance();
    if (!instance) return;
    const url = instance.getDataURL({ type: "png", pixelRatio: 2, backgroundColor: "#fff" });
    const a = document.createElement("a");
    a.href = url;
    a.download = `${chartTitle.replace(/\s+/g, "_")}.png`;
    a.click();
  };

  return (
    <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
      <ChartHeader
        chartTitle={chartTitle}
        lineage={cell.lineage}
        filtering={filtering}
        filterHint={filterHint}
        onExportPng={exportPng}
        onTruncate={() => truncateFrom(cellIndex)}
      />

      <div className="relative">
        {filtering && (
          <div className="absolute inset-0 bg-white/50 z-10 flex items-center justify-center">
            <span className="text-[12px] text-accent font-medium">Applying filter…</span>
          </div>
        )}
        {cell.opId === "viz_map" ? (
          <MapCanvas payload={cell.spec as unknown as MapPayload} />
        ) : (
          <EChartsWrapper spec={spec} onEvents={onEvents} echartsRef={echartsRef} />
        )}
      </div>

      <div className="px-3.5 py-2 border-t border-border bg-panel2 flex items-center justify-between gap-3">
        <FilterInstruction opId={cell.opId} />
        {cell.opId === "viz_timeline" && timelineRange && !filtering && (
          <span className="text-[11px] text-textdim">
            {timelineRange.min} → {timelineRange.max}
          </span>
        )}
      </div>
    </div>
  );
}

function FilterInstruction({ opId }: { opId: string }) {
  const hints: Record<string, string> = {
    viz_histogram: "Click on a bar to filter by that bin.",
    viz_bar_topn: "Click on a bar to filter by that category.",
    viz_scatter: "Use the rectangle or lasso tool (top right toolbox) to select points and filter.",
    viz_timeline: "Use the slider to select a range, then click Apply.",
    viz_heatmap: "Click on a cell to filter by that combination of values.",
  };
  const hint = hints[opId];
  if (!hint) return null;
  return <p className="text-[11px] text-textmute italic">{hint}</p>;
}
