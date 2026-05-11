import {
  DndContext,
  DragOverlay,
  type DragEndEvent,
  type DragStartEvent,
  PointerSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { useEffect, useState } from "react";

import { useHistory, useSession } from "@/api/hooks";
import { ErrorToast } from "@/components/ui/ErrorToast";
import { Header } from "@/components/layout/Header";
import { NotebookPage } from "@/components/notebook/NotebookPage";
import { UploadPanel } from "@/components/notebook/UploadPanel";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";

export default function App() {
  const { data: session } = useSession();
  const cells = useNotebookStore((s) => s.cells);
  const initNotebook = useNotebookStore((s) => s.initNotebook);
  const truncateFrom = useNotebookStore((s) => s.truncateFrom);
  const setSlot = useUIStore((s) => s.setSlot);
  const setError = useUIStore((s) => s.setError);
  const vizCellId = useUIStore((s) => s.vizCellId);
  const [dragChip, setDragChip] = useState<{ column: string; colType: string } | null>(null);

  const { data: history } = useHistory(!!session?.has_data);

  // Initialize notebook root cell once after upload/page reload
  useEffect(() => {
    if (!session?.has_data || cells.length > 0 || !history) return;
    const root = history.states.find((s) => s.parent_id === null) ?? history.states[0];
    if (!root) return;
    initNotebook({
      id: crypto.randomUUID(),
      type: "table",
      stateId: root.id,
      description: root.description,
      rowCount: root.count,
      lineage: [],
      // Root cell represents the uploaded dataset — no op produced it.
      opChain: [],
    });
  }, [session?.has_data, history, cells.length, initNotebook]);

  // Clear notebook when dataset is removed (only once session is confirmed loaded)
  useEffect(() => {
    if (session === undefined) return; // still loading — don't clear persisted state
    if (!session.has_data && cells.length > 0) {
      truncateFrom(0);
    }
  }, [session]); // eslint-disable-line react-hooks/exhaustive-deps

  // When the persisted root stateId no longer matches the backend, reset
  // (handles server restart / new dataset upload since last session)
  useEffect(() => {
    if (!session?.has_data || !history || history.states.length === 0) return;
    if (cells.length === 0) return;
    const rootStateId = cells[0].type === "table" ? cells[0].stateId : null;
    const backendRoot = history.states.find((s) => s.parent_id === null) ?? history.states[0];
    if (rootStateId && backendRoot && rootStateId !== backendRoot.id) {
      truncateFrom(0);
    }
  }, [session?.has_data, history]); // eslint-disable-line react-hooks/exhaustive-deps

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }));

  const onDragStart = (e: DragStartEvent) => {
    const d = e.active.data.current as { kind: string; column: string; type: string } | undefined;
    if (d?.kind === "column") setDragChip({ column: d.column, colType: d.type });
  };

  const onDragEnd = (e: DragEndEvent) => {
    setDragChip(null);
    const dragged = e.active.data.current as
      | { kind: "column"; column: string; type: string }
      | undefined;
    const target = e.over?.data.current as
      | { kind: "vp-slot"; cellId: string; slotName: string; accepts: string }
      | undefined;

    if (!dragged || !target || target.kind !== "vp-slot") return;

    // Only accept drops targeting the currently open viz panel
    if (target.cellId !== vizCellId) return;

    if (target.accepts !== "any" && dragged.type !== target.accepts) {
      setError(
        `Tipo incompatibile: ${dragged.column} è ${dragged.type}, lo slot vuole ${target.accepts}.`,
      );
      return;
    }
    setSlot(target.slotName, dragged.column, dragged.type);
  };

  if (!session) {
    return (
      <div className="min-h-screen flex items-center justify-center text-textmute">Connecting…</div>
    );
  }

  if (!session.has_data) {
    return (
      <div className="min-h-screen">
        <Header />
        <UploadPanel />
      </div>
    );
  }

  const rootCell = cells.find((c) => c.type === "table");
  const totalRows = rootCell?.type === "table" ? rootCell.rowCount : undefined;

  return (
    <DndContext sensors={sensors} onDragStart={onDragStart} onDragEnd={onDragEnd}>
      <div className="h-screen flex flex-col bg-slate-50">
        <Header totalRows={totalRows} />
        <ErrorToast />
        <main className="flex-1 overflow-y-auto overflow-x-hidden">
          <NotebookPage />
        </main>
      </div>
      <DragOverlay dropAnimation={null}>
        {dragChip && (
          <div
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border
                          border-accent bg-panel shadow-card text-[12px] text-text font-mono
                          opacity-90 pointer-events-none select-none"
          >
            <span className="text-[10px] text-accent font-bold">
              {dragChip.colType[0].toUpperCase()}
            </span>
            {dragChip.column}
          </div>
        )}
      </DragOverlay>
    </DndContext>
  );
}
