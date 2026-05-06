import { DndContext, type DragEndEvent, PointerSensor, useSensor, useSensors } from "@dnd-kit/core";

import { useHistory, useSession } from "@/api/hooks";
import { ChartBuilder } from "@/components/ChartBuilder";
import { ChartCanvas } from "@/components/ChartCanvas";
import { ColumnPalette } from "@/components/ColumnPalette";
import { DialogModal } from "@/components/DialogModal";
import { ErrorToast } from "@/components/ErrorToast";
import { Header } from "@/components/Header";
import { HistoryStrip } from "@/components/HistoryStrip";
import { MenuBar } from "@/components/MenuBar";
import { TablePreview } from "@/components/TablePreview";
import { UploadPanel } from "@/components/UploadPanel";
import { useUIStore } from "@/store/ui";

/**
 * App root. Two states:
 *  - no dataset → `<UploadPanel />`
 *  - dataset    → header / menu / history / dialog-error / palette+builder+canvas / table
 *
 * The `<DndContext>` here is global so a chip dragged from the palette
 * can land on a slot anywhere in the chart builder. `onDragEnd` is the
 * one place we route the drop into the UI store.
 */
export default function App() {
  const { data: session } = useSession();
  const setSlot = useUIStore((s) => s.setSlot);
  const setError = useUIStore((s) => s.setError);

  const sensors = useSensors(
    useSensor(PointerSensor, { activationConstraint: { distance: 4 } })
  );

  const onDragEnd = (e: DragEndEvent) => {
    const dragged = e.active.data.current as
      | { kind: "column"; column: string; type: string }
      | undefined;
    const target = e.over?.data.current as
      | { kind: "slot"; slotName: string; accepts: string }
      | undefined;
    if (!dragged || !target) return;
    if (target.accepts !== "any" && dragged.type !== target.accepts) {
      setError(
        `Type mismatch: ${dragged.column} is ${dragged.type}, slot wants ${target.accepts}.`
      );
      return;
    }
    setSlot(target.slotName, dragged.column, dragged.type);
  };

  if (!session) {
    return (
      <div className="min-h-screen flex items-center justify-center text-textmute">
        Connecting…
      </div>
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

  return (
    <DndContext sensors={sensors} onDragEnd={onDragEnd}>
      <PostUploadView />
    </DndContext>
  );
}

function PostUploadView() {
  const { data: history } = useHistory(true);
  const totalRows = history?.states.find((s) => s.is_current)?.count;

  return (
    <div className="min-h-screen flex flex-col">
      <Header totalRows={totalRows} />
      <MenuBar />
      <HistoryStrip />
      <ErrorToast />

      <div className="flex flex-1 min-h-0">
        <ColumnPalette />
        <main className="flex-1 min-w-0 flex flex-col p-1">
          <ChartBuilder />
          <ChartCanvas />
          <TablePreview />
        </main>
      </div>

      <DialogModal />
    </div>
  );
}
