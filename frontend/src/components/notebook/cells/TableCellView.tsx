import { useState } from "react";
import type { TableCellData } from "@/types/notebook.types";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";
import { ManipulationPanel } from "@/components/notebook/data/ManipulationPanel";
import { TablePreview } from "@/components/notebook/data/TablePreview";
import { VisualizationPanel } from "@/components/notebook/charts/VisualizationPanel";
import { Button } from "@/components/ui/Button";
import { X, LayoutGrid, BarChart3 } from "lucide-react";

type PanelMode = "none" | "manipulation" | "visualization";

interface TableCellViewProps {
  cell: TableCellData;
  cellIndex: number;
  isRoot: boolean;
}

export function TableCellView({ cell, cellIndex, isRoot }: TableCellViewProps) {
  const [panel, setPanel] = useState<PanelMode>("none");
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);
  const openVizPanel = useUIStore((s) => s.openVizPanel);
  const closeVizPanel = useUIStore((s) => s.closeVizPanel);

  const handleOpenPanel = (mode: PanelMode) => {
    if (panel === mode) {
      setPanel("none");
      closeVizPanel();
      return;
    }
    setPanel(mode);
    if (mode === "visualization") {
      openVizPanel(cell.id);
    } else {
      closeVizPanel();
    }
  };

  const handleClose = () => {
    setPanel("none");
    closeVizPanel();
  };

  return (
    <div className="flex flex-col">
      <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
        <header
          className="flex items-start justify-between gap-3 px-3.5 py-2.5
                           bg-panel2 border-b border-border"
        >
          <div className="flex flex-col gap-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-[10px] uppercase tracking-[1.4px] text-textmute font-semibold shrink-0">
                {isRoot ? "Dataset" : "Table"}
              </span>
              <span className="text-[12px] text-textdim truncate max-w-[400px]">
                {cell.description}
              </span>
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
          <div className="flex items-center gap-2 ml-auto">
            <span className="font-mono text-[11px] text-textdim">
              {cell.rowCount.toLocaleString()} rows
            </span>
            <a
              href={`/api/export?state_id=${cell.stateId}`}
              download
              title="Export as CSV"
              className="text-[11px] text-textmute hover:text-text transition-colors px-1"
            >
              ↓ CSV
            </a>
            {!isRoot && (
              <Button
                variant="danger"
                size="sm"
                onClick={() => truncateFrom(cellIndex)}
                title="Delete this cell and all cells below"
                className="px-1 border-none"
              >
                <X size={14} />
              </Button>
            )}
          </div>
        </header>

        <TablePreview stateId={cell.stateId} />
      </div>

      <div className="mt-3 flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <Button
            onClick={() => handleOpenPanel("manipulation")}
            variant={panel === "manipulation" ? "primary" : "secondary"}
            className="rounded-lg"
          >
            <LayoutGrid size={14} /> Manipulation
          </Button>
          <Button
            onClick={() => handleOpenPanel("visualization")}
            variant={panel === "visualization" ? "primary" : "secondary"}
            className="rounded-lg"
          >
            <BarChart3 size={14} /> Visualization
          </Button>
        </div>

        {panel !== "none" && (
          <div
            className="bg-panel border border-border rounded-lg p-4 shadow-card
                          border-l-4 border-l-accent"
          >
            <div className="flex items-center justify-between mb-3">
              <span className="text-[11px] uppercase tracking-[1px] font-semibold text-accent">
                {panel === "manipulation" ? "Data Manipulation" : "Visualization"}
              </span>
              <Button variant="ghost" size="sm" onClick={handleClose} className="px-1">
                <X size={16} />
              </Button>
            </div>

            {panel === "manipulation" && (
              <ManipulationPanel cell={cell} cellIndex={cellIndex} onClose={handleClose} />
            )}
            {panel === "visualization" && (
              <VisualizationPanel cell={cell} cellIndex={cellIndex} onClose={handleClose} />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
