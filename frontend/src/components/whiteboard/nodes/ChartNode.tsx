import { memo, useRef } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";
import { BarChart3, Download, X } from "lucide-react";
import ReactECharts from "echarts-for-react";
import { useNotebookStore } from "@/store/notebook";
import { useChartFiltering } from "@/hooks/useChartFiltering";
import { useChartEvents } from "@/hooks/useChartEvents";
import { EChartsWrapper } from "@/components/notebook/charts/EChartsWrapper";
import { MapCanvas } from "@/components/notebook/charts/MapCanvas";
import { CellActionArea } from "@/components/notebook/cells/CellActionArea";
import { LineageTrail } from "@/components/ui/LineageTrail";
import { SimpleTooltip } from "@/components/ui/Tooltip";
import { Label } from "@/components/ui/Label";
import { NodeActions } from "@/components/whiteboard/nodes/NodeActions";
import { useVizCatalog } from "@/hooks/api/useVizCatalog";
import { useNodeAutoResize } from "@/hooks/useNodeAutoResize";
import { buildInteractiveSpec } from "@/utils/charts";
import type { ChartCellData } from "@/types/notebook";
import type { MapPayload } from "@/types/execution";

export const ChartNode = memo(function ChartNode({ id, data }: NodeProps) {
  const cell = data as unknown as ChartCellData;
  const echartsRef = useRef<ReactECharts>(null);
  const deleteSubtree = useNotebookStore((s) => s.deleteSubtree);
  const setStoredTimelineRange = useNotebookStore((s) => s.setChartTimelineRange);
  const containerRef = useNodeAutoResize(id);

  const { filterHint, setFilterHint, timelineRange, setTimelineRange, applyFilter, filtering } =
    useChartFiltering(cell.id, cell.opId, cell.timelineRange);

  const spec = buildInteractiveSpec(cell.opId, cell.spec, timelineRange);

  const handleTimelineRangeChange = (range: typeof timelineRange) => {
    setTimelineRange(range);
    setStoredTimelineRange(cell.id, range);
  };

  const onEvents = useChartEvents(
    cell.opId,
    cell.spec,
    echartsRef,
    applyFilter,
    setFilterHint,
    handleTimelineRangeChange,
  );

  const exportPng = () => {
    const instance = echartsRef.current?.getEchartsInstance();
    if (!instance) return;
    const url = instance.getDataURL({ type: "png", pixelRatio: 2, backgroundColor: "#fff" });
    const a = document.createElement("a");
    a.href = url;
    const namePart = cell.lineage[cell.lineage.length - 1] || "chart";
    const cleanName = namePart
      .replace(/[^a-zA-Z0-9\s_-]/g, "")
      .replace(/[\s_-]+/g, "_")
      .trim();
    a.download = `${cleanName || "chart"}.png`;
    a.click();
  };

  const { data: catalog } = useVizCatalog();
  const filterInstruction = catalog?.charts.find((c) => c.id === cell.opId)?.filter_hint;

  return (
    <div ref={containerRef} className="w-[920px]">
      <Handle
        type="target"
        position={Position.Top}
        id="top"
        className="!bg-slate-400 !w-2.5 !h-2.5"
      />

      <div className="flex flex-col">
        <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
          <header className="flex items-center justify-between gap-3 px-3.5 py-2.5 bg-panel2 border-b border-border h-13">
            <div className="flex items-center gap-2 min-w-0 flex-1">
              <Label
                variant="accent"
                size="sm"
                tracking="wider"
                className="shrink-0 flex items-center gap-1.5"
              >
                <BarChart3 size={14} /> Chart
              </Label>
              <div className="w-px h-3 bg-border shrink-0" />
              <LineageTrail lineage={cell.lineage} />
            </div>
            <div className="flex items-center gap-2 ml-auto shrink-0">
              {filtering && (
                <span className="text-[11px] text-textmute animate-pulse whitespace-nowrap">
                  Filtering…
                </span>
              )}
              {filterHint && !filtering && (
                <span className="text-[11px] text-textdim whitespace-nowrap">{filterHint}</span>
              )}
              <SimpleTooltip content="Export as PNG">
                <button
                  onClick={exportPng}
                  className="text-[11px] text-textmute hover:text-text transition-colors flex items-center gap-1 h-6 px-1.5 whitespace-nowrap"
                >
                  <Download size={12} /> PNG
                </button>
              </SimpleTooltip>
              <NodeActions nodeId={cell.id} />
              <SimpleTooltip content="Delete this cell and all cells below">
                <button
                  onClick={() => deleteSubtree(cell.id)}
                  className="text-[11px] text-textmute hover:text-danger transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-danger/5 shrink-0"
                >
                  <X size={15} />
                </button>
              </SimpleTooltip>
            </div>
          </header>

          <div className="nodrag relative">
            {filtering && (
              <div className="absolute inset-0 bg-panel/50 z-10 flex items-center justify-center">
                <span className="text-[12px] text-accent font-medium">Applying filter…</span>
              </div>
            )}
            {cell.opId === "viz_map" ? (
              <MapCanvas payload={cell.spec as unknown as MapPayload} chartId={cell.id} />
            ) : (
              <EChartsWrapper spec={spec} onEvents={onEvents} echartsRef={echartsRef} />
            )}
          </div>

          <div className="px-3.5 py-2 border-t border-border bg-panel2 flex items-center justify-between gap-3 min-w-0">
            <div className="truncate">
              {filterInstruction && (
                <span className="text-[11px] text-textmute">{filterInstruction}</span>
              )}
            </div>
            {cell.opId === "viz_timeline" && timelineRange && !filtering && (
              <span className="text-[11px] text-textdim whitespace-nowrap shrink-0">
                {timelineRange.min} → {timelineRange.max}
              </span>
            )}
          </div>
        </div>

        <div className="nodrag">
          <CellActionArea cellId={cell.id} stateId={cell.sourceStateId} />
        </div>
      </div>

      <Handle
        type="source"
        position={Position.Bottom}
        id="bottom"
        className="!bg-slate-400 !w-2.5 !h-2.5"
      />
      <Handle
        type="source"
        position={Position.Left}
        id="left"
        className="!bg-slate-400 !w-2.5 !h-2.5"
      />
      <Handle
        type="source"
        position={Position.Right}
        id="right"
        className="!bg-slate-400 !w-2.5 !h-2.5"
      />
    </div>
  );
});
