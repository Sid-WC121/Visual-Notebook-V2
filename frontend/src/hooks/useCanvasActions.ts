import { useCallback } from "react";
import { useReactFlow } from "@xyflow/react";
import { useNotebookStore } from "@/store/notebook";

// Must match the node card width / height in TableNode.tsx / ChartNode.tsx.
const NODE_W = 920;
const NODE_H = 560;

/**
 * Canvas-wide actions that used to live as helper fns inside
 * WhiteboardCanvas.tsx. Pulling them into a hook means both the canvas
 * toolbar AND the per-node action buttons can call them without duplicating
 * the zoom/center math.
 */
export function useCanvasActions() {
  const rf = useReactFlow();
  const formatTree = useNotebookStore((s) => s.formatTree);
  const centerAndAlign = useNotebookStore((s) => s.centerAndAlign);

  /** Centre a single node in the viewport and zoom in close. */
  const focusNode = useCallback(
    (nodeId: string, duration = 500) => {
      const node = rf.getNode(nodeId);
      if (!node) return;
      const container = document.querySelector(".react-flow");
      const rect = container?.getBoundingClientRect();
      const viewW = rect?.width ?? 1024;
      const viewH = rect?.height ?? 700;
      const zoom = Math.min(viewW / (NODE_W * 1.15), viewH / (NODE_H * 1.15), 1);
      rf.setCenter(node.position.x + NODE_W / 2, node.position.y + NODE_H / 2, {
        zoom,
        duration,
      });
    },
    [rf],
  );

  /** Re-flow ancestors into a single column above the node, then focus it. */
  const focusAndAlign = useCallback(
    (nodeId: string) => {
      centerAndAlign(nodeId);
      // Wait a tick so the layout transition is committed before zooming.
      setTimeout(() => focusNode(nodeId), 80);
    },
    [centerAndAlign, focusNode],
  );

  /** Auto-layout the whole tree and fit the whole canvas in view. */
  const layoutAndFit = useCallback(() => {
    formatTree();
    setTimeout(() => rf.fitView({ duration: 500, padding: 0.2, maxZoom: 1 }), 80);
  }, [formatTree, rf]);

  /** Just fit everything in view without touching positions. */
  const fitAll = useCallback(() => {
    rf.fitView({ duration: 350, padding: 0.2, maxZoom: 1 });
  }, [rf]);

  return { focusNode, focusAndAlign, layoutAndFit, fitAll };
}
