import { memo } from "react";
import { Handle, Position, type NodeProps, useReactFlow } from "@xyflow/react";
import { Database, Table, Download, X, Maximize2 } from "lucide-react";
import { useNotebookStore } from "@/store/notebook";
import { TablePreview } from "@/components/notebook/data/TablePreview";
import { CellActionArea } from "@/components/notebook/cells/CellActionArea";
import { LineageTrail } from "@/components/ui/LineageTrail";
import { SimpleTooltip } from "@/components/ui/Tooltip";
import { Label } from "@/components/ui/Label";
import { formatCount } from "@/utils/format";
import type { TableCellData } from "@/types/notebook";

export const TableNode = memo(function TableNode({ data }: NodeProps) {
  const cell = data as unknown as TableCellData;
  const isRoot = cell.parentId === null;
  const deleteSubtree = useNotebookStore((s) => s.deleteSubtree);
  const { fitView } = useReactFlow();

  return (
    <div className="w-[860px]">
      <Handle type="target" position={Position.Top} id="top" className="!bg-slate-400 !w-2.5 !h-2.5" />

      <div className="flex flex-col">
        <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
          <header className="flex items-center justify-between gap-3 px-3.5 py-2.5 bg-panel2 border-b border-border h-13">
            <div className="flex items-center gap-2 min-w-0 flex-1">
              <Label variant="accent" size="sm" tracking="wider" className="shrink-0 flex items-center gap-1.5">
                {isRoot ? <Database size={14} /> : <Table size={14} />}
                {isRoot ? "Dataset" : "Table"}
              </Label>
              <div className="w-px h-3 bg-border shrink-0" />
              <LineageTrail lineage={cell.lineage} />
            </div>
            <div className="flex items-center gap-3 ml-auto shrink-0">
              <span className="font-mono text-[11px] text-textdim whitespace-nowrap">
                {formatCount(cell.rowCount, "row")}
              </span>
              <SimpleTooltip content="Focus on this node">
                <button
                  onClick={() => fitView({ nodes: [{ id: cell.id }], duration: 500, maxZoom: 1 })}
                  className="text-textmute hover:text-text transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-panel2"
                >
                  <Maximize2 size={12} />
                </button>
              </SimpleTooltip>
              <SimpleTooltip content="Export this state as CSV">
                <a
                  href={`/api/export?state_id=${cell.stateId}`}
                  download
                  className="text-[11px] text-textmute hover:text-text transition-colors flex items-center gap-1 h-6 px-1.5 whitespace-nowrap"
                >
                  <Download size={12} /> CSV
                </a>
              </SimpleTooltip>
              {!isRoot && (
                <SimpleTooltip content="Delete this cell and all cells below">
                  <button
                    onClick={() => deleteSubtree(cell.id)}
                    className="text-[11px] text-textmute hover:text-danger transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-danger/5 shrink-0"
                  >
                    <X size={15} />
                  </button>
                </SimpleTooltip>
              )}
            </div>
          </header>
          <div className="nodrag">
            <TablePreview stateId={cell.stateId} />
          </div>
        </div>

        <div className="nodrag">
          <CellActionArea cellId={cell.id} stateId={cell.stateId} />
        </div>
      </div>

      <Handle type="source" position={Position.Bottom} id="bottom" className="!bg-slate-400 !w-2.5 !h-2.5" />
      <Handle type="source" position={Position.Left} id="left" className="!bg-slate-400 !w-2.5 !h-2.5" />
      <Handle type="source" position={Position.Right} id="right" className="!bg-slate-400 !w-2.5 !h-2.5" />
    </div>
  );
});
