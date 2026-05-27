import { useSidebarStore } from "@/store/sidebar";
import { Button } from "@/components/ui/Button";
import { LayoutGrid, BarChart3 } from "lucide-react";

export interface CellActionAreaProps {
  cellId: string;
  stateId: string;
}

export function CellActionArea({ cellId, stateId }: CellActionAreaProps) {
  const {
    open,
    cellId: activeCellId,
    mode,
    openManipulation,
    openVisualization,
    close,
  } = useSidebarStore();

  const isActiveManip = open && activeCellId === cellId && mode === "manipulation";
  const isActiveViz = open && activeCellId === cellId && mode === "visualization";

  const toggleManipulation = () => {
    if (isActiveManip) close();
    else openManipulation(cellId, stateId);
  };

  const toggleVisualization = () => {
    if (isActiveViz) close();
    else openVisualization(cellId, stateId);
  };

  return (
    <div className="mt-3 flex gap-2">
      <Button
        onClick={toggleManipulation}
        variant={isActiveManip ? "primary" : "secondary"}
        className="rounded-lg flex-1 justify-center"
      >
        <LayoutGrid size={14} /> Manipulation
      </Button>
      <Button
        onClick={toggleVisualization}
        variant={isActiveViz ? "primary" : "secondary"}
        className="rounded-lg flex-1 justify-center"
      >
        <BarChart3 size={14} /> Visualization
      </Button>
    </div>
  );
}
