import { useEffect, useRef } from "react";
import { useNotebookStore } from "@/store/notebook";
import { NotebookContent } from "@/components/notebook/NotebookContent";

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
    <>
      <NotebookContent cells={cells} />
      <div ref={bottomRef} />
    </>
  );
}
