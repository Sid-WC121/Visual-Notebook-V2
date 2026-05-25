import { DndContext, DragOverlay, PointerSensor, useSensor, useSensors } from "@dnd-kit/core";
import { useHistory } from "@/hooks/api/useHistory";
import { useSession } from "@/hooks/api/useSession";
import { ErrorToast } from "@/components/ui/ErrorToast";
import { Header } from "@/components/layout/Header";
import { WhiteboardCanvas } from "@/components/whiteboard/WhiteboardCanvas";
import { SidebarPanel } from "@/components/layout/SidebarPanel";
import { UploadPanel } from "@/components/notebook/data/UploadPanel";
import { useNotebookStore } from "@/store/notebook";
import { useDragAndDrop } from "@/hooks/useDragAndDrop";
import { useNotebookInitialization } from "@/hooks/useNotebookInitialization";
import { Badge } from "@/components/ui/Badge";

export default function App() {
  const { data: session } = useSession();
  const cells = useNotebookStore((s) => s.cells);

  const { dragChip, onDragStart, onDragEnd } = useDragAndDrop();
  const { data: history } = useHistory(!!session?.has_data);

  useNotebookInitialization(session, history);

  const sensors = useSensors(useSensor(PointerSensor, { activationConstraint: { distance: 4 } }));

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
      <div className="h-screen flex flex-col bg-bg">
        <Header totalRows={totalRows} />
        <ErrorToast />
        <main className="flex-1 overflow-hidden relative">
          <WhiteboardCanvas />
          <SidebarPanel />
        </main>
      </div>
      <DragOverlay dropAnimation={null}>
        {dragChip && (
          <div className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-accent bg-panel shadow-card text-[12px] text-text font-mono opacity-90 pointer-events-none select-none">
            <Badge variant="accent" className="font-bold border-none bg-transparent px-0">
              {dragChip.colType[0].toUpperCase()}
            </Badge>
            {dragChip.column}
          </div>
        )}
      </DragOverlay>
    </DndContext>
  );
}
