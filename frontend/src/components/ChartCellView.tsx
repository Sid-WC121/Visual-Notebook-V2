import ReactECharts from "echarts-for-react";
import { useCallback, useEffect, useRef, useState } from "react";

import type { ChartCellData, MapPayload } from "@/api/types";
import { useNotebookStore } from "@/store/notebook";
import { MapCanvas } from "./MapCanvas";

interface ChartCellViewProps {
  cell: ChartCellData;
  cellIndex: number;
}

interface FilterOp {
  op_id: string;
  params: Record<string, unknown>;
}

import { SimpleTooltip } from "./Tooltip";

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

  // Chart-triggered filter. `applyChainAfterChart` replaces the previous
  // same-chart filter (if any) before cascading — so clicking a *different*
  // histogram bin / bar / scatter brush feels like swapping the selection,
  // not AND-ing the two filters together.
  const applyFilter = useCallback(
    async (ops: FilterOp[]) => {
      setFilterHint(null);
      await applyChainAfterChart(cellIndex, cell.id, ops);
    },
    [applyChainAfterChart, cellIndex, cell.id],
  );

  const filtering = isCascading;

  // Auto-apply timeline filter 700 ms after the slider stops moving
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
  }, [timelineRange]); // eslint-disable-line react-hooks/exhaustive-deps

  // Build the merged spec: add brush for scatter, dataZoom for timeline
  const spec = buildInteractiveSpec(cell.opId, cell.spec);

  // For timeline, override datazoom handler inline so we can access echartsRef as fallback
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

            // Primary: batch or top-level
            const raw = p.batch?.[0] ?? p;
            let sv = raw.startValue;
            let ev = raw.endValue;

            // Fallback: read from ECharts instance option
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
      <header
        className="flex items-start justify-between gap-3 px-3.5 py-2.5
                         bg-panel2 border-b border-border"
      >
        <div className="flex flex-col gap-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase tracking-[1.4px] text-accent font-semibold flex-shrink-0">
              ▦ Chart
            </span>
            <span className="text-[12px] text-textdim">{chartTitle}</span>
          </div>
          {cell.lineage.length > 0 && (
            <div className="flex flex-wrap gap-1">
              {cell.lineage.map((step, i) => (
                <span
                  key={i}
                  className="inline-flex items-center px-1.5 py-0.5 rounded text-[10px]
                             bg-indigo-50 text-indigo-700 font-mono border border-indigo-100"
                >
                  {step}
                </span>
              ))}
            </div>
          )}
        </div>
        <div className="flex items-center gap-3 ml-auto">
          {filtering && <span className="text-[11px] text-textmute animate-pulse">Filtering…</span>}
          {filterHint && !filtering && (
            <span className="text-[11px] text-textdim">{filterHint}</span>
          )}
          <SimpleTooltip content="Export as PNG">
            <button
              onClick={exportPng}
              className="text-[11px] text-textmute hover:text-text transition-colors px-1"
            >
              ↓ PNG
            </button>
          </SimpleTooltip>
          <SimpleTooltip content="Delete this cell and all cells below">
            <button
              onClick={() => truncateFrom(cellIndex)}
              className="text-[11px] text-textmute hover:text-red-600 transition-colors px-1"
            >
              ✕
            </button>
          </SimpleTooltip>
        </div>
      </header>

      <div className="relative">
        {filtering && (
          <div className="absolute inset-0 bg-white/50 z-10 flex items-center justify-center">
            <span className="text-[12px] text-accent font-medium">Applying filter…</span>
          </div>
        )}
        {cell.opId === "viz_map" ? (
          // Maps come back from the backend as a custom `MapPayload`
          // (`{kind, center, points, ...}`), not an ECharts option — render
          // them with Leaflet via `MapCanvas` instead.
          <MapCanvas payload={cell.spec as unknown as MapPayload} />
        ) : (
          <ReactECharts
            ref={echartsRef}
            option={spec}
            notMerge
            style={{ height: 380, width: "100%" }}
            onEvents={onEvents}
          />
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

// ── Interactive spec builder ──────────────────────────────────────────

function buildInteractiveSpec(opId: string, spec: Record<string, unknown>) {
  if (opId === "viz_scatter") {
    return {
      ...spec,
      brush: {
        toolbox: ["rect", "polygon", "clear"],
        brushStyle: { borderWidth: 1, color: "rgba(79,70,229,0.1)", borderColor: "#4f46e5" },
      },
      toolbox: {
        feature: {
          brush: { type: ["rect", "polygon", "clear"] },
        },
        right: 8,
        top: 8,
      },
    };
  }
  if (opId === "viz_timeline") {
    return {
      ...spec,
      dataZoom: [
        {
          type: "slider",
          xAxisIndex: 0,
          bottom: 4,
          height: 20,
          borderColor: "#e2e8f0",
          fillerColor: "rgba(79,70,229,0.1)",
          handleStyle: { color: "#4f46e5" },
          moveHandleStyle: { color: "#4f46e5" },
          textStyle: { color: "#64748b", fontSize: 10 },
        },
      ],
      grid: { ...((spec.grid as object) ?? {}), bottom: 60 },
    };
  }
  return spec;
}

// ── Event handlers per chart type ─────────────────────────────────────

function buildEventHandlers(
  opId: string,
  spec: Record<string, unknown>,
  applyFilter: (ops: FilterOp[]) => void,
  setFilterHint: (hint: string | null) => void,
  setTimelineRange?: (r: { min: string; max: string; xCol: string } | null) => void,
): Record<string, (params: unknown) => void> {
  if (opId === "viz_histogram") {
    return {
      click: (params) => {
        const p = params as { dataIndex: number };
        const edges = spec._binEdges as number[] | undefined;
        const col = spec._column as string | undefined;
        if (!edges || !col) return;
        const min = edges[p.dataIndex];
        const max = edges[p.dataIndex + 1];
        if (min === undefined || max === undefined) return;
        setFilterHint(`Filtering ${col}: [${min.toFixed(2)}, ${max.toFixed(2)}]`);
        applyFilter([{ op_id: "filter_range", params: { column: col, min, max } }]);
      },
      mouseover: (params) => {
        const p = params as { dataIndex: number };
        const edges = spec._binEdges as number[] | undefined;
        const col = spec._column as string | undefined;
        if (!edges || !col) return;
        const min = edges[p.dataIndex];
        const max = edges[p.dataIndex + 1];
        if (min !== undefined && max !== undefined) {
          setFilterHint(`Click to filter: ${col} ∈ [${min.toFixed(2)}, ${max.toFixed(2)}]`);
        }
      },
      mouseout: () => setFilterHint(null),
    };
  }

  if (opId === "viz_bar_topn") {
    return {
      click: (params) => {
        const p = params as { name: string };
        const col = spec._column as string | undefined;
        if (!col || !p.name) return;
        setFilterHint(`Filtering ${col} = "${p.name}"`);
        applyFilter([{ op_id: "filter_in_values", params: { column: col, values: [p.name] } }]);
      },
      mouseover: (params) => {
        const p = params as { name: string };
        const col = spec._column as string | undefined;
        if (!col || !p.name) return;
        setFilterHint(`Click to filter: ${col} = "${p.name}"`);
      },
      mouseout: () => setFilterHint(null),
    };
  }

  if (opId === "viz_scatter") {
    return {
      brushSelected: (params) => {
        const p = params as {
          batch: { selected: { seriesIndex: number; dataIndex: number[] }[] }[];
        };
        const selected = p.batch?.[0]?.selected?.[0];
        if (!selected || selected.dataIndex.length === 0) return;

        const xCol = spec._x as string | undefined;
        const yCol = spec._y as string | undefined;
        if (!xCol || !yCol) return;

        const series = (spec.series as { data: [number, number][] }[])[0];
        if (!series?.data) return;

        const pts = selected.dataIndex.map((i) => series.data[i]).filter(Boolean);
        if (pts.length === 0) return;

        const xMin = Math.min(...pts.map((pt) => pt[0]));
        const xMax = Math.max(...pts.map((pt) => pt[0]));
        const yMin = Math.min(...pts.map((pt) => pt[1]));
        const yMax = Math.max(...pts.map((pt) => pt[1]));

        setFilterHint(`Filtering ${pts.length} points selected`);
        applyFilter([
          { op_id: "filter_range", params: { column: xCol, min: xMin, max: xMax } },
          { op_id: "filter_range", params: { column: yCol, min: yMin, max: yMax } },
        ]);
      },
    };
  }

  if (opId === "viz_timeline") {
    return {
      datazoom: (params) => {
        const p = params as {
          startValue?: unknown;
          endValue?: unknown;
          batch?: { startValue?: unknown; endValue?: unknown }[];
        };
        console.log("[tl:datazoom] raw params=", JSON.stringify(p));
        const xCol = spec._x as string | undefined;
        if (!xCol) return;
        const raw = p.batch?.[0] ?? p;
        console.log("[tl:datazoom] raw.startValue=", raw.startValue, "raw.endValue=", raw.endValue);
        if (raw.startValue === undefined || raw.endValue === undefined) return;
        const toDate = (v: unknown) =>
          typeof v === "number" ? new Date(v).toISOString().split("T")[0] : String(v);
        const min = toDate(raw.startValue);
        const max = toDate(raw.endValue);
        console.log("[tl:datazoom] setting range:", min, "→", max);
        setFilterHint(`${xCol}: ${min} → ${max}`);
        setTimelineRange?.({ min, max, xCol });
      },
    };
  }

  if (opId === "viz_heatmap") {
    return {
      click: (params) => {
        const p = params as { data: [number, number, number] };
        const xCol = spec._x as string | undefined;
        const yCol = spec._y as string | undefined;
        if (!xCol || !yCol || !p.data) return;
        const xCategories = (spec.xAxis as { data?: string[] } | undefined)?.data ?? [];
        const yCategories = (spec.yAxis as { data?: string[] } | undefined)?.data ?? [];
        const xIdx = p.data[0];
        const yIdx = p.data[1];
        const xVal = xCategories[xIdx];
        const yVal = yCategories[yIdx];
        if (xVal === undefined || yVal === undefined) return;

        const xType = spec._xColType as string | undefined;
        const yType = spec._yColType as string | undefined;
        const xEdges = spec._xBinEdges as unknown[] | undefined;
        const yEdges = spec._yBinEdges as unknown[] | undefined;

        const makeOp = (
          col: string,
          idx: number,
          colType: string | undefined,
          edges: unknown[] | undefined,
          label: string,
        ) => {
          if ((colType === "numeric" || colType === "temporal") && edges) {
            return {
              op_id: "filter_range",
              params: { column: col, min: edges[idx], max: edges[idx + 1] },
            };
          }
          return { op_id: "filter_equals", params: { column: col, value: label } };
        };

        setFilterHint(`Filtering ${xCol}="${xVal}", ${yCol}="${yVal}"`);
        applyFilter([
          makeOp(xCol, xIdx, xType, xEdges, xVal),
          makeOp(yCol, yIdx, yType, yEdges, yVal),
        ]);
      },
    };
  }

  return {};
}

// ── Filter instruction hint ───────────────────────────────────────────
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
