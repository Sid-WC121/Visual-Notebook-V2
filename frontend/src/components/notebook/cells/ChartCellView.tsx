import { FILTER_HINTS } from "@/constants/charts";
import ReactECharts from "echarts-for-react";
import { useRef } from "react";
import type { MapPayload } from "@/types/execution";
import type { ChartCellViewProps } from "@/types/props";
import { useNotebookStore } from "@/store/notebook";
import { useChartFiltering } from "@/hooks/useChartFiltering";
import { MapCanvas } from "@/components/notebook/charts/MapCanvas";
import { ChartHeader } from "@/components/notebook/charts/ChartHeader";
import { EChartsWrapper } from "@/components/notebook/charts/EChartsWrapper";
import { buildInteractiveSpec, buildEventHandlers } from "@/utils/charts";

export function ChartCellView({ cell, cellIndex }: ChartCellViewProps) {
  const echartsRef = useRef<ReactECharts>(null);
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);

  const { filterHint, setFilterHint, timelineRange, setTimelineRange, applyFilter, filtering } =
    useChartFiltering(cell.id, cellIndex, cell.opId);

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

            const formatRangeValue = (v: unknown) => {
              if (typeof v === "number") return new Date(v).toISOString().split("T")[0];
              const s = String(v);
              if (s.includes("T")) {
                const [d, t] = s.split("T");
                const timePart = t.split(".")[0];
                const hm = timePart.split(":").slice(0, 2).join(":");
                return hm === "00:00" ? d : `${d} ${hm}`;
              }
              return s;
            };

            const min = formatRangeValue(sv);
            const max = formatRangeValue(ev);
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
          <div className="absolute inset-0 bg-panel/50 z-10 flex items-center justify-center">
            <span className="text-[12px] text-accent font-medium">Applying filter…</span>
          </div>
        )}
        {cell.opId === "viz_map" ? (
          <MapCanvas payload={cell.spec as unknown as MapPayload} />
        ) : (
          <EChartsWrapper spec={spec} onEvents={onEvents} echartsRef={echartsRef} />
        )}
      </div>

      <div className="px-3.5 py-2 border-t border-border bg-panel2 flex items-center justify-between gap-3 min-w-0">
        <div className="truncate">
          <FilterInstruction opId={cell.opId} />
        </div>
        {cell.opId === "viz_timeline" && timelineRange && !filtering && (
          <span className="text-[11px] text-textdim whitespace-nowrap shrink-0">
            {timelineRange.min} → {timelineRange.max}
          </span>
        )}
      </div>
    </div>
  );
}

function FilterInstruction({ opId }: { opId: string }) {
  const hint = FILTER_HINTS[opId];
  if (!hint) return null;
  return <span className="text-[11px] text-textmute">{hint}</span>;
}
