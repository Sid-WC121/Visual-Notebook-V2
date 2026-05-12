import { useNotebookStore } from "@/store/notebook";
import { TablePreview } from "@/components/notebook/data/TablePreview";
import { CellActionArea } from "@/components/notebook/CellActionArea";
import { Badge } from "@/components/ui/Badge";
import { Label } from "@/components/ui/Label";
import { SimpleTooltip } from "@/components/ui/Tooltip";
import { X, Download, Database, Table, ChevronRight } from "lucide-react";
import { cn } from "@/utils/cn";
import type { TableCellData } from "@/types/notebook";
import React from "react";

export interface TableCellViewProps {
  cell: TableCellData;
  cellIndex: number;
  isRoot: boolean;
}

export function TableCellView({ cell, cellIndex, isRoot }: TableCellViewProps) {
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);
  const scrollRef = React.useRef<HTMLDivElement>(null);
  const [overflow, setOverflow] = React.useState({ left: false, right: false });

  const checkScroll = () => {
    const el = scrollRef.current;
    if (el) {
      setOverflow({
        left: el.scrollLeft > 4,
        right: el.scrollLeft + el.clientWidth < el.scrollWidth - 4,
      });
    }
  };

  React.useEffect(() => {
    const el = scrollRef.current;
    if (el) {
      el.scrollLeft = el.scrollWidth;
      const timer = setTimeout(checkScroll, 0);
      el.addEventListener("scroll", checkScroll);
      window.addEventListener("resize", checkScroll);
      return () => {
        clearTimeout(timer);
        el.removeEventListener("scroll", checkScroll);
        window.removeEventListener("resize", checkScroll);
      };
    }
  }, [cell.lineage]);

  const maskClass = React.useMemo(() => {
    if (overflow.left && overflow.right) return "mask-fade-both";
    if (overflow.left) return "mask-fade-left";
    if (overflow.right) return "mask-fade-right";
    return "";
  }, [overflow]);

  return (
    <div className="flex flex-col">
      <div className="bg-panel border border-border rounded-lg shadow-card overflow-hidden">
        <header className="flex items-center justify-between gap-3 px-3.5 py-2.5 bg-panel2 border-b border-border h-[52px]">
          <div className="flex items-center gap-2 min-w-0 flex-1">
            <Label
              variant="accent"
              size="sm"
              tracking="wider"
              className="shrink-0 flex items-center gap-1.5"
            >
              {isRoot ? <Database size={14} /> : <Table size={14} />}
              {isRoot ? "Dataset" : "Table"}
            </Label>
            <div className="w-px h-3 bg-border shrink-0" />
            <div className="relative flex-1 min-w-0 h-full flex items-center">
              <div
                ref={scrollRef}
                className={cn(
                  "flex items-center gap-1 overflow-x-auto no-scrollbar transition-[mask-image]",
                  maskClass,
                )}
              >
                <div className="flex items-center gap-1 shrink-0 pl-1">
                  {cell.lineage.map((step, i) => (
                    <React.Fragment key={i}>
                      {i > 0 && <ChevronRight size={10} className="text-textmute shrink-0" />}
                      <SimpleTooltip content={step}>
                        <Badge variant="indigo" className="cursor-default whitespace-nowrap">
                          {step}
                        </Badge>
                      </SimpleTooltip>
                    </React.Fragment>
                  ))}
                </div>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3 ml-auto shrink-0">
            <span className="font-mono text-[11px] text-textdim whitespace-nowrap">
              {cell.rowCount.toLocaleString()} rows
            </span>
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
                  onClick={() => truncateFrom(cellIndex)}
                  className="text-[11px] text-textmute hover:text-danger transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-danger/5 shrink-0"
                >
                  <X size={15} />
                </button>
              </SimpleTooltip>
            )}
          </div>
        </header>

        <TablePreview stateId={cell.stateId} />
      </div>

      <CellActionArea cellId={cell.id} stateId={cell.stateId} cellIndex={cellIndex} />
    </div>
  );
}
