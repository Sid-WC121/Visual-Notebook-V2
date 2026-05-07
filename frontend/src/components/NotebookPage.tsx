import { useEffect, useRef } from "react";

import type { CellData } from "@/api/types";
import { useNotebookStore } from "@/store/notebook";
import { ChartCellView } from "./ChartCellView";
import { TableCellView } from "./TableCellView";

export function NotebookPage() {
  const cells = useNotebookStore((s) => s.cells);
  const bottomRef = useRef<HTMLDivElement>(null);
  const prevLength = useRef(cells.length);

  // Scroll to new cell when appended
  useEffect(() => {
    if (cells.length > prevLength.current) {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    prevLength.current = cells.length;
  }, [cells.length]);

  return (
    <div className="flex flex-col gap-6 p-4 max-w-5xl mx-auto pb-24">
      {cells.map((cell, index) => (
        <CellWrapper key={cell.id} cell={cell} index={index} total={cells.length} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}

interface CellWrapperProps {
  cell: CellData;
  index: number;
  total: number;
}

function CellWrapper({ cell, index }: CellWrapperProps) {
  if (cell.type === "table") {
    return (
      <TableCellView
        cell={cell}
        cellIndex={index}
        isRoot={index === 0}
      />
    );
  }
  if (cell.type === "chart") {
    return (
      <ChartCellView
        cell={cell}
        cellIndex={index}
      />
    );
  }
  return null;
}
