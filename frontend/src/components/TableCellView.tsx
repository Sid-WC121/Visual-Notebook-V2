import clsx from "clsx";
import { useState } from "react";

import { useCascadeUpdate, useOperations } from "@/api/hooks";
import type { TableCellData } from "@/api/types";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";
import { ManipulationPanel, OpForm } from "./ManipulationPanel";
import { TablePreview } from "./TablePreview";
import { VisualizationPanel } from "./VisualizationPanel";

type PanelMode = "none" | "manipulation" | "visualization" | "edit";

interface TableCellViewProps {
  cell: TableCellData;
  cellIndex: number;
  isRoot: boolean;
}

export function TableCellView({ cell, cellIndex, isRoot }: TableCellViewProps) {
  const [panel, setPanel] = useState<PanelMode>("none");
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);
  const cells = useNotebookStore((s) => s.cells);
  const openVizPanel = useUIStore((s) => s.openVizPanel);
  const closeVizPanel = useUIStore((s) => s.closeVizPanel);
  const cascadeUpdate = useCascadeUpdate();
  const { data: ops } = useOperations();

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
      {/* Cell card */}
      <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
        {/* Header */}
        <header className="flex items-start justify-between gap-3 px-3.5 py-2.5
                           bg-panel2 border-b border-border">
          <div className="flex flex-col gap-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-[10px] uppercase tracking-[1.4px] text-textmute font-semibold flex-shrink-0">
                {isRoot ? "Dataset" : "Tabella"}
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
              {cell.rowCount.toLocaleString()} righe
            </span>
            <a
              href={`/api/export?state_id=${cell.stateId}`}
              download
              title="Esporta come CSV"
              className="text-[11px] text-textmute hover:text-text transition-colors px-1"
            >
              ↓ CSV
            </a>
            {!isRoot && (
              <button
                onClick={() => truncateFrom(cellIndex)}
                title="Elimina questa cella e quelle sotto"
                className="text-[11px] text-textmute hover:text-red-600 transition-colors px-1"
              >
                ✕
              </button>
            )}
          </div>
        </header>

        {/* Table preview */}
        <TablePreview stateId={cell.stateId} />
      </div>

      {/* Toolbar below */}
      <div className="ml-6 mt-2 flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <button
            onClick={() => handleOpenPanel("manipulation")}
            className={clsx(
              "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border",
              "text-[12px] font-medium transition-colors",
              panel === "manipulation"
                ? "bg-accent border-accent text-white"
                : "bg-panel border-border text-text hover:bg-panel2 hover:border-border2"
            )}
          >
            <span className="text-[14px]">⊞</span>
            + Manipolazione
          </button>
          <button
            onClick={() => handleOpenPanel("visualization")}
            className={clsx(
              "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border",
              "text-[12px] font-medium transition-colors",
              panel === "visualization"
                ? "bg-accent border-accent text-white"
                : "bg-panel border-border text-text hover:bg-panel2 hover:border-border2"
            )}
          >
            <span className="text-[14px]">▦</span>
            + Visualizzazione
          </button>
          {!isRoot && cell.opId && (
            <button
              onClick={() => handleOpenPanel("edit")}
              className={clsx(
                "inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border",
                "text-[12px] font-medium transition-colors",
                panel === "edit"
                  ? "bg-accent border-accent text-white"
                  : "bg-panel border-border text-textmute hover:bg-panel2 hover:border-border2"
              )}
            >
              <span className="text-[13px]">✎</span>
              Modifica
            </button>
          )}
        </div>

        {/* Inline panel */}
        {panel !== "none" && (
          <div className="bg-panel border border-border rounded-lg p-4 shadow-card
                          border-l-4 border-l-accent">
            <div className="flex items-center justify-between mb-3">
              <span className="text-[11px] uppercase tracking-[1px] font-semibold text-accent">
                {panel === "manipulation" ? "Manipolazione dati" : panel === "edit" ? "Modifica operazione" : "Visualizzazione"}
              </span>
              <button
                onClick={handleClose}
                className="text-textmute hover:text-text transition-colors text-[14px] px-1"
              >
                ✕
              </button>
            </div>

            {panel === "manipulation" && (
              <ManipulationPanel
                cell={cell}
                cellIndex={cellIndex}
                onClose={handleClose}
              />
            )}
            {panel === "visualization" && (
              <VisualizationPanel
                cell={cell}
                cellIndex={cellIndex}
                onClose={handleClose}
              />
            )}
            {panel === "edit" && cell.opId && cell.sourceStateId && (() => {
              const op = ops?.operations.find((o) => o.id === cell.opId);
              if (!op) return <p className="text-[12px] text-textmute">Operazione non trovata.</p>;
              return (
                <OpForm
                  op={op}
                  stateId={cell.sourceStateId}
                  parentLineage={cell.lineage.slice(0, -1)}
                  initialValues={cell.opParams}
                  submitLabel="Aggiorna"
                  onBack={handleClose}
                  onSuccess={(newCell) => {
                    if (newCell.type !== "table") return;
                    cascadeUpdate.mutate(
                      { cells, fromIndex: cellIndex, newEditedCell: newCell },
                      { onSuccess: handleClose }
                    );
                  }}
                />
              );
            })()}
            {cascadeUpdate.isPending && panel === "edit" && (
              <p className="text-[11px] text-textmute mt-2">Aggiornamento in cascata…</p>
            )}
            {cascadeUpdate.error && panel === "edit" && (
              <p className="text-[11px] text-red-600 mt-2">
                {(cascadeUpdate.error as Error).message}
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
