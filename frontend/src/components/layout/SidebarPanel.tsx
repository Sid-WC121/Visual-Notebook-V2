import { useEffect } from "react";
import { X, LayoutGrid, BarChart3 } from "lucide-react";
import { useSidebarStore } from "@/store/sidebar";
import { useVizStore } from "@/store/viz";
import { ManipulationPanel } from "@/components/notebook/data/ManipulationPanel";
import { VisualizationPanel } from "@/components/notebook/charts/VisualizationPanel";
import { Label } from "@/components/ui/Label";
import { Button } from "@/components/ui/Button";

export function SidebarPanel() {
  const { open, cellId, stateId, mode, close } = useSidebarStore();
  const { openVizPanel, closeVizPanel } = useVizStore();

  useEffect(() => {
    if (open && mode === "visualization" && cellId) {
      openVizPanel(cellId);
    } else if (!open) {
      closeVizPanel();
    }
  }, [open, mode, cellId, openVizPanel, closeVizPanel]);

  if (!open || !cellId || !stateId || !mode) return null;

  return (
    <div className="absolute inset-y-0 right-0 w-[420px] flex flex-col bg-panel border-l border-border shadow-card z-30 overflow-hidden">
      <header className="flex items-center justify-between gap-3 px-4 py-3 bg-panel2 border-b border-border shrink-0">
        <Label variant="accent" size="sm" tracking="wider" className="flex items-center gap-1.5">
          {mode === "manipulation" ? (
            <>
              <LayoutGrid size={14} /> Data Manipulation
            </>
          ) : (
            <>
              <BarChart3 size={14} /> Visualization
            </>
          )}
        </Label>
        <Button variant="ghost" size="sm" onClick={close} className="px-1">
          <X size={16} />
        </Button>
      </header>

      <div className="flex-1 overflow-y-auto p-4">
        {mode === "manipulation" && (
          <ManipulationPanel stateId={stateId} cellId={cellId} onClose={close} />
        )}
        {mode === "visualization" && (
          <VisualizationPanel cellId={cellId} stateId={stateId} onClose={close} />
        )}
      </div>
    </div>
  );
}
