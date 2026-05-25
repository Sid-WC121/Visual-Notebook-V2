import { Maximize2, LayoutGrid, RefreshCw } from "lucide-react";
import { useCanvasActions } from "@/hooks/useCanvasActions";
import { SimpleTooltip } from "@/components/ui/Tooltip";

/**
 * Floating toolbar at the top-right of the whiteboard. Surfaces the actions
 * that used to be reachable only via right-click on the pane, so users on
 * trackpads / touchpads can find them at a glance.
 *
 * Lives outside `<ReactFlow>` (positioned absolutely on the canvas container)
 * so its clicks don't fire pane events.
 */
export function CanvasToolbar() {
  const { layoutAndFit, fitAll } = useCanvasActions();

  return (
    <div className="absolute top-3 right-3 z-20 flex items-center gap-1 rounded-lg border border-border bg-panel/95 backdrop-blur-sm shadow-card p-1">
      <SimpleTooltip content="Auto-layout the tree">
        <button
          onClick={layoutAndFit}
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-[11px] font-medium text-textd hover:bg-accent50 hover:text-accent transition-colors"
        >
          <LayoutGrid size={13} />
          <span>Format tree</span>
        </button>
      </SimpleTooltip>

      <div className="w-px h-5 bg-border" />

      <SimpleTooltip content="Fit everything in view">
        <button
          onClick={fitAll}
          className="flex items-center justify-center h-7 w-7 rounded-md text-textd hover:bg-accent50 hover:text-accent transition-colors"
          aria-label="Fit view"
        >
          <Maximize2 size={13} />
        </button>
      </SimpleTooltip>

      <SimpleTooltip content="Re-layout AND fit (reset view)">
        <button
          onClick={() => {
            layoutAndFit();
          }}
          className="flex items-center justify-center h-7 w-7 rounded-md text-textd hover:bg-accent50 hover:text-accent transition-colors"
          aria-label="Reset view"
        >
          <RefreshCw size={13} />
        </button>
      </SimpleTooltip>
    </div>
  );
}
