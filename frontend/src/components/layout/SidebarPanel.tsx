import { useCallback, useEffect, useRef, useState } from "react";
import { X, LayoutGrid, BarChart3, GripVertical, Minus, Square } from "lucide-react";
import { useSidebarStore } from "@/store/sidebar";
import { useUiStore } from "@/store/ui";
import { useVizStore } from "@/store/viz";
import { ManipulationPanel } from "@/components/notebook/data/ManipulationPanel";
import { VisualizationPanel } from "@/components/notebook/charts/VisualizationPanel";
import { Label } from "@/components/ui/Label";
import { Button } from "@/components/ui/Button";

const PANEL_WIDTH = 420;
const PANEL_MAX_HEIGHT = "calc(100vh - 100px)";
const COLLAPSED_W = 200;

/**
 * Floating, draggable sidebar — replaces the old fixed-edge panel.
 *
 * - Drag handle in the header (grab icon + title) repositions the window.
 * - Minimise → collapses to a small pill on the same top-left anchor.
 * - Position and collapsed state live in `useUiStore`, so they survive
 *   panel switches (manipulation ↔ visualization) and re-opens.
 */
export function SidebarPanel() {
  const { open, cellId, stateId, mode, close } = useSidebarStore();
  const { openVizPanel, closeVizPanel } = useVizStore();
  const position = useUiStore((s) => s.sidebarPosition);
  const setPosition = useUiStore((s) => s.setSidebarPosition);
  const collapsed = useUiStore((s) => s.sidebarCollapsed);
  const toggleCollapsed = useUiStore((s) => s.toggleSidebarCollapsed);

  useEffect(() => {
    if (open && mode === "visualization" && cellId) {
      openVizPanel(cellId);
    } else if (!open) {
      closeVizPanel();
    }
  }, [open, mode, cellId, openVizPanel, closeVizPanel]);

  // ---- drag handling ----
  const dragStateRef = useRef<{
    startMouseX: number;
    startMouseY: number;
    startPosX: number;
    startPosY: number;
  } | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const onMouseMove = useCallback(
    (e: MouseEvent) => {
      const ds = dragStateRef.current;
      if (!ds) return;
      const dx = e.clientX - ds.startMouseX;
      const dy = e.clientY - ds.startMouseY;
      const next = {
        x: Math.max(0, ds.startPosX + dx),
        y: Math.max(0, ds.startPosY + dy),
      };
      // Constrain to viewport (account for the panel's own width/height)
      const maxX = window.innerWidth - (collapsed ? COLLAPSED_W : PANEL_WIDTH);
      const maxY = window.innerHeight - 60;
      next.x = Math.min(next.x, maxX);
      next.y = Math.min(next.y, maxY);
      setPosition(next);
    },
    [collapsed, setPosition],
  );

  const mouseUpHandlerRef = useRef<(() => void) | null>(null);

  const onDragHandleMouseDown = useCallback(
    (e: React.MouseEvent) => {
      e.preventDefault();
      dragStateRef.current = {
        startMouseX: e.clientX,
        startMouseY: e.clientY,
        startPosX: position.x,
        startPosY: position.y,
      };
      setIsDragging(true);
      window.addEventListener("mousemove", onMouseMove);
      const onMouseUp = () => {
        dragStateRef.current = null;
        setIsDragging(false);
        window.removeEventListener("mousemove", onMouseMove);
        window.removeEventListener("mouseup", onMouseUp);
      };
      mouseUpHandlerRef.current = onMouseUp;
      window.addEventListener("mouseup", onMouseUp);
    },
    [position.x, position.y, onMouseMove],
  );

  // Cleanup if unmounted mid-drag
  useEffect(() => {
    return () => {
      window.removeEventListener("mousemove", onMouseMove);
      if (mouseUpHandlerRef.current) {
        window.removeEventListener("mouseup", mouseUpHandlerRef.current);
      }
    };
  }, [onMouseMove]);

  if (!open || !cellId || !stateId || !mode) return null;

  const modeLabel =
    mode === "manipulation" ? (
      <>
        <LayoutGrid size={14} /> Data Manipulation
      </>
    ) : (
      <>
        <BarChart3 size={14} /> Visualization
      </>
    );

  // Collapsed pill: just header, no body.
  if (collapsed) {
    return (
      <div
        style={{ left: position.x, top: position.y, width: COLLAPSED_W }}
        className="fixed z-40 flex items-center gap-2 px-2 py-1.5 bg-panel border border-border rounded-lg shadow-card"
      >
        <button
          onMouseDown={onDragHandleMouseDown}
          className={
            "flex items-center justify-center h-6 w-5 text-textmute hover:text-textd transition-colors " +
            (isDragging ? "cursor-grabbing" : "cursor-grab")
          }
          aria-label="Drag panel"
        >
          <GripVertical size={13} />
        </button>
        <Label
          variant="accent"
          size="sm"
          tracking="wider"
          className="flex items-center gap-1.5 min-w-0 flex-1 truncate"
        >
          {modeLabel}
        </Label>
        <button
          onClick={toggleCollapsed}
          className="flex items-center justify-center h-6 w-6 rounded-md text-textmute hover:text-text hover:bg-panel2 transition-colors"
          aria-label="Expand panel"
          title="Expand"
        >
          <Square size={11} />
        </button>
        <button
          onClick={close}
          className="flex items-center justify-center h-6 w-6 rounded-md text-textmute hover:text-danger hover:bg-danger/5 transition-colors"
          aria-label="Close panel"
        >
          <X size={13} />
        </button>
      </div>
    );
  }

  return (
    <div
      style={{
        left: position.x,
        top: position.y,
        width: PANEL_WIDTH,
        maxHeight: PANEL_MAX_HEIGHT,
      }}
      className={
        "fixed z-40 flex flex-col bg-panel border border-border rounded-lg shadow-card overflow-hidden " +
        (isDragging ? "select-none" : "")
      }
    >
      <header
        onMouseDown={onDragHandleMouseDown}
        className={
          "flex items-center justify-between gap-3 px-3 py-2.5 bg-panel2 border-b border-border shrink-0 " +
          (isDragging ? "cursor-grabbing" : "cursor-grab") +
          " select-none"
        }
      >
        <div className="flex items-center gap-2 min-w-0">
          <GripVertical size={13} className="text-textmute shrink-0" />
          <Label variant="accent" size="sm" tracking="wider" className="flex items-center gap-1.5">
            {modeLabel}
          </Label>
        </div>
        <div
          // Stop the drag handler from firing on these buttons
          onMouseDown={(e) => e.stopPropagation()}
          className="flex items-center gap-1"
        >
          <button
            onClick={toggleCollapsed}
            className="flex items-center justify-center h-6 w-6 rounded-md text-textmute hover:text-text hover:bg-panel transition-colors"
            aria-label="Minimise panel"
            title="Minimise"
          >
            <Minus size={13} />
          </button>
          <Button variant="ghost" size="sm" onClick={close} className="px-1">
            <X size={15} />
          </Button>
        </div>
      </header>

      <div className="flex-1 overflow-y-auto p-4">
        {mode === "manipulation" && (
          <ManipulationPanel stateId={stateId} cellId={cellId} onClose={close} />
        )}
        {mode === "visualization" && (
          <VisualizationPanel key={cellId} cellId={cellId} stateId={stateId} onClose={close} />
        )}
      </div>
    </div>
  );
}
