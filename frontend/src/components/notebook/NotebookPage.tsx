import { useEffect, useRef } from "react";
import { useNotebookStore } from "@/store/notebook";
import { CellWrapper } from "@/components/notebook/CellWrapper";

export function NotebookPage() {
  const cells = useNotebookStore((s) => s.cells);
  const lastAction = useNotebookStore((s) => s.lastAction);
  const bottomRef = useRef<HTMLDivElement>(null);
  const prevLength = useRef(cells.length);

  useEffect(() => {
    if (cells.length > prevLength.current && lastAction === "append") {
      bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
    prevLength.current = cells.length;
  }, [cells.length, lastAction]);

  return (
    <div className="flex flex-col gap-6 p-4 max-w-5xl mx-auto pb-24">
      {cells.map((cell, index) => (
        <CellWrapper key={cell.id} cell={cell} index={index} total={cells.length} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}
