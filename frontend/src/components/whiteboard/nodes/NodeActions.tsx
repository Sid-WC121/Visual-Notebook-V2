import { Crosshair, AlignVerticalSpaceAround, ScrollText } from "lucide-react";
import { useCanvasActions } from "@/hooks/useCanvasActions";
import { useFocusChain } from "@/hooks/useFocusChain";
import { SimpleTooltip } from "@/components/ui/Tooltip";

/**
 * Inline node header buttons that mirror the right-click "Focus" and
 * "Focus and Align" actions. Same handlers as the context menu — just
 * surfaced so the user doesn't need to right-click to discover them.
 *
 * Styled as compact icon buttons (h-6 w-6), sitting in the node header
 * strip next to Download/Delete so they don't bloat the layout.
 */
export function NodeActions({ nodeId }: { nodeId: string }) {
  const { focusNode, focusAndAlign } = useCanvasActions();
  const { enter } = useFocusChain();

  return (
    <>
      <SimpleTooltip content="Focus this node">
        <button
          onClick={() => focusNode(nodeId)}
          className="text-[11px] text-textmute hover:text-accent transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-accent50 shrink-0"
          aria-label="Focus node"
        >
          <Crosshair size={13} />
        </button>
      </SimpleTooltip>
      <SimpleTooltip content="Focus & align ancestors above">
        <button
          onClick={() => focusAndAlign(nodeId)}
          className="text-[11px] text-textmute hover:text-accent transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-accent50 shrink-0"
          aria-label="Focus and align node"
        >
          <AlignVerticalSpaceAround size={13} />
        </button>
      </SimpleTooltip>
      <SimpleTooltip content="Enter notebook-scroll mode on this chain">
        <button
          onClick={() => enter(nodeId)}
          className="text-[11px] text-textmute hover:text-accent transition-colors flex items-center justify-center h-6 w-6 rounded-md hover:bg-accent50 shrink-0"
          aria-label="Enter notebook scroll mode"
        >
          <ScrollText size={13} />
        </button>
      </SimpleTooltip>
    </>
  );
}
