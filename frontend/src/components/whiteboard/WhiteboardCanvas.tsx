import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import {
  ReactFlow,
  ReactFlowProvider,
  MarkerType,
  Panel,
  useReactFlow,
  type Node,
  type Edge,
  type NodeChange,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useNotebookStore, GRID } from "@/store/notebook";
import { useUiStore } from "@/store/ui";
import { TableNode } from "@/components/whiteboard/nodes/TableNode";
import { ChartNode } from "@/components/whiteboard/nodes/ChartNode";
import { TextNode } from "@/components/whiteboard/nodes/TextNode";
import { GhostNode } from "@/components/whiteboard/nodes/GhostNode";
import { CanvasToolbar } from "@/components/whiteboard/CanvasToolbar";
import { FocusChainHUD } from "@/components/whiteboard/FocusChainHUD";
import { GraphMiniMap } from "@/components/whiteboard/GraphMiniMap";
import type { CellData } from "@/types/notebook";

const GHOST_ID = "__drag-ghost__";

const nodeTypes = {
  tableNode: TableNode,
  chartNode: ChartNode,
  textNode: TextNode,
  ghostNode: GhostNode,
};

// Node dimensions (must match the w-[920px] and h in the node components)
const NODE_W = 920;
const NODE_H = 560;

type ReactFlowActions = {
  fitView: (opts?: { duration?: number }) => void;
  setCenter: (x: number, y: number, opts?: { zoom?: number; duration?: number }) => void;
  getNode: (id: string) => { position: { x: number; y: number } } | undefined;
  getViewport: () => { x: number; y: number; zoom: number };
  setViewport: (
    viewport: { x: number; y: number; zoom: number },
    opts?: { duration?: number },
  ) => Promise<boolean>;
};

type ContextMenuState = { x: number; y: number; nodeId: string | null };

// Bridge rendered inside <ReactFlow> to keep actions ref fresh.
function ReactFlowBridge({
  actionsRef,
}: {
  actionsRef: React.MutableRefObject<ReactFlowActions | null>;
}) {
  const { fitView, setCenter, getNode, getViewport, setViewport } = useReactFlow();

  useEffect(() => {
    actionsRef.current = {
      fitView,
      setCenter,
      getNode,
      getViewport,
      setViewport,
    } as ReactFlowActions;

    return () => {
      actionsRef.current = null;
    };
  }, [actionsRef, fitView, getNode, getViewport, setCenter, setViewport]);

  return null;
}

const SCROLLABLE_OVERFLOW = /(auto|scroll|overlay)/;
const WHEEL_INTERACTIVE_SELECTOR =
  "input, textarea, select, [contenteditable='true'], .leaflet-container";

function getNormalizedWheelDelta(e: WheelEvent) {
  const multiplier = e.deltaMode === 1 ? 20 : 1;
  let deltaX = e.deltaX * multiplier;
  let deltaY = e.deltaY * multiplier;

  if (e.shiftKey && Math.abs(deltaX) < Math.abs(deltaY)) {
    deltaX = deltaY;
    deltaY = 0;
  }

  return { deltaX, deltaY };
}

function canScrollAxis(el: HTMLElement, axis: "x" | "y", delta: number) {
  if (Math.abs(delta) < 0.5) return false;

  const scroll = axis === "x" ? el.scrollLeft : el.scrollTop;
  const client = axis === "x" ? el.clientWidth : el.clientHeight;
  const size = axis === "x" ? el.scrollWidth : el.scrollHeight;

  if (size <= client) return false;
  if (delta < 0) return scroll > 0;
  return scroll + client < size - 1;
}

function canElementScrollWheel(el: HTMLElement, deltaX: number, deltaY: number) {
  const style = window.getComputedStyle(el);
  const canScrollX = SCROLLABLE_OVERFLOW.test(style.overflowX) && canScrollAxis(el, "x", deltaX);
  const canScrollY = SCROLLABLE_OVERFLOW.test(style.overflowY) && canScrollAxis(el, "y", deltaY);

  return canScrollX || canScrollY;
}

function getWheelScroller(
  e: WheelEvent,
  boundary: HTMLElement,
  deltaX: number,
  deltaY: number,
): HTMLElement | null {
  const target = e.target;
  if (!(target instanceof Element)) return null;
  if (target.closest(WHEEL_INTERACTIVE_SELECTOR)) return null;

  let el: HTMLElement | null = target instanceof HTMLElement ? target : target.parentElement;

  while (el && el !== boundary) {
    if (canElementScrollWheel(el, deltaX, deltaY)) return el;
    el = el.parentElement;
  }

  return null;
}

// Zoom the viewport onto a specific node using setCenter + calculated zoom.
// More reliable than fitView({ nodes: [...] }) across ReactFlow versions.
function zoomToNode(rf: ReactFlowActions, nodeId: string, duration = 500) {
  const node = rf.getNode(nodeId);
  if (!node) return;
  const container = document.querySelector(".react-flow");
  const rect = container?.getBoundingClientRect();
  const viewW = rect?.width ?? 1024;
  const viewH = rect?.height ?? 700;
  const zoom = Math.min(viewW / (NODE_W * 1.15), viewH / (NODE_H * 1.15), 1);
  rf.setCenter(node.position.x + NODE_W / 2, node.position.y + NODE_H / 2, { zoom, duration });
}

function cellsToNodes(cells: CellData[]): Node[] {
  return cells.map((cell) => {
    const isText = cell.type === "text";
    const w = isText ? (cell as import("@/types/notebook").TextCellData).width || 400 : NODE_W;
    const h = isText ? (cell as import("@/types/notebook").TextCellData).height || 200 : NODE_H;
    return {
      id: cell.id,
      type: cell.type === "table" ? "tableNode" : cell.type === "text" ? "textNode" : "chartNode",
      position: cell.position,
      data: cell as unknown as Record<string, unknown>,
      dragHandle: undefined,
      width: w,
      height: h,
    };
  });
}

// Edge styling — a thin slate-400 line with a small open-style arrowhead.
// Heavier strokes were tested but felt visually noisy: the lineage tree
// has lots of edges and a delicate hairline reads better than a bold one.
// `Arrow` (open V) is lighter than `ArrowClosed` (filled triangle).
const EDGE_STROKE = "#94a3b8";
const EDGE_WIDTH = 1.5;
const EDGE_MARKER_SIZE = 14;

function cellsToEdges(cells: CellData[]): Edge[] {
  return cells
    .filter((c) => c.parentId !== null && c.type !== "text")
    .map((c) => {
      const parent = cells.find((p) => p.id === c.parentId);
      const deltaX = parent ? c.position.x - parent.position.x : 0;
      // Route from a side handle when child is offset, so the edge curves
      // around sibling nodes instead of passing through them.
      const sourceHandle =
        deltaX > GRID.cellW / 2 ? "right" : deltaX < -GRID.cellW / 2 ? "left" : "bottom";
      return {
        id: `e-${c.parentId}-${c.id}`,
        source: c.parentId!,
        target: c.id,
        sourceHandle,
        targetHandle: "top",
        // ReactFlow's "default" edge IS a bezier curve. The previous
        // "bezier" string isn't a registered edge type and was falling
        // back silently with a console warning on every render.
        type: "default",
        style: { stroke: EDGE_STROKE, strokeWidth: EDGE_WIDTH },
        markerEnd: {
          type: MarkerType.Arrow,
          color: EDGE_STROKE,
          width: EDGE_MARKER_SIZE,
          height: EDGE_MARKER_SIZE,
          strokeWidth: 1.5,
        },
        animated: false,
        zIndex: 0,
      };
    });
}

/**
 * Outer wrapper: provides the ReactFlow zustand context so that
 * `useReactFlow()` calls inside the canvas component (and any hook it
 * uses, like `useFocusChain` → `useCanvasActions`) work even at the
 * level above the `<ReactFlow>` element.
 */
export function WhiteboardCanvas() {
  return (
    <ReactFlowProvider>
      <WhiteboardCanvasInner />
    </ReactFlowProvider>
  );
}

function WhiteboardCanvasInner() {
  const cells = useNotebookStore((s) => s.cells);
  const updateNodePosition = useNotebookStore((s) => s.updateNodePosition);
  const formatTree = useNotebookStore((s) => s.formatTree);
  const centerAndAlign = useNotebookStore((s) => s.centerAndAlign);
  const appendTextCell = useNotebookStore((s) => s.appendTextCell);
  // External "fit view" requests — currently fired after notebook import so
  // the user sees the restored cells instead of stale viewport coords.
  const fitViewRequestId = useUiStore((s) => s.fitViewRequestId);

  const [ghostPos, setGhostPos] = useState<{ x: number; y: number } | null>(null);
  const [dragPos, setDragPos] = useState<{ id: string; x: number; y: number } | null>(null);
  const [contextMenu, setContextMenu] = useState<ContextMenuState | null>(null);
  const actionsRef = useRef<ReactFlowActions | null>(null);
  const wrapperRef = useRef<HTMLDivElement | null>(null);

  const baseNodes = cellsToNodes(cells).map((n) =>
    dragPos?.id === n.id ? { ...n, position: { x: dragPos.x, y: dragPos.y } } : n,
  );
  const nodes: Node[] = ghostPos
    ? [
        ...baseNodes,
        {
          id: GHOST_ID,
          type: "ghostNode",
          position: ghostPos,
          data: {},
          selectable: false,
          draggable: false,
          zIndex: -1,
          // Without explicit dimensions ReactFlow logs a "node not initialised"
          // warning on every drag tick.
          width: NODE_W,
          height: NODE_H,
        },
      ]
    : baseNodes;

  const edges = cellsToEdges(cells);

  const onNodesChange = useCallback(
    (changes: NodeChange[]) => {
      for (const change of changes) {
        if (change.type === "position" && change.dragging === false && change.position) {
          const { x, y } = change.position;
          const targetCol = Math.round(x / GRID.cellW);
          const targetRow = Math.round(y / GRID.cellH);
          const occupied = cells.some(
            (c) =>
              c.id !== change.id &&
              Math.round(c.position.x / GRID.cellW) === targetCol &&
              Math.round(c.position.y / GRID.cellH) === targetRow,
          );
          if (!occupied) {
            updateNodePosition(change.id, {
              x: targetCol * GRID.cellW,
              y: targetRow * GRID.cellH,
            });
          }
        }
      }
    },
    [updateNodePosition, cells],
  );

  const onNodeDrag = useCallback((_: React.MouseEvent, node: Node) => {
    if (node.id === GHOST_ID) return;
    setDragPos({ id: node.id, x: node.position.x, y: node.position.y });
    const tx = Math.round(node.position.x / GRID.cellW) * GRID.cellW;
    const ty = Math.round(node.position.y / GRID.cellH) * GRID.cellH;
    setGhostPos({ x: tx, y: ty });
  }, []);

  const onNodeDragStop = useCallback(() => {
    setGhostPos(null);
    setDragPos(null);
  }, []);

  const onNodeContextMenu = useCallback((e: React.MouseEvent, node: Node) => {
    e.preventDefault();
    setContextMenu({ x: e.clientX, y: e.clientY, nodeId: node.id });
  }, []);

  const onPaneContextMenu = useCallback((e: React.MouseEvent | MouseEvent) => {
    e.preventDefault();
    setContextMenu({
      x: (e as React.MouseEvent).clientX,
      y: (e as React.MouseEvent).clientY,
      nodeId: null,
    });
  }, []);

  const closeMenu = useCallback(() => setContextMenu(null), []);

  useEffect(() => {
    const el = wrapperRef.current;
    if (!el) return;

    const onWheel = (e: WheelEvent) => {
      if (e.ctrlKey || e.metaKey) return;

      const { deltaX, deltaY } = getNormalizedWheelDelta(e);
      if (deltaX === 0 && deltaY === 0) return;

      const wheelScroller = getWheelScroller(e, el, deltaX, deltaY);
      if (wheelScroller) {
        e.preventDefault();
        e.stopPropagation();
        wheelScroller.scrollBy({ left: deltaX, top: deltaY });
        return;
      }

      const rf = actionsRef.current;
      if (!rf) return;

      e.preventDefault();
      e.stopPropagation();

      const viewport = rf.getViewport();
      void rf.setViewport({
        x: viewport.x - deltaX,
        y: viewport.y - deltaY,
        zoom: viewport.zoom,
      });
    };

    el.addEventListener("wheel", onWheel, { passive: false, capture: true });
    return () =>
      el.removeEventListener("wheel", onWheel, { capture: true } as EventListenerOptions);
  }, []);

  // External "fit view" requests — currently fired after notebook import so
  // the user sees the restored cells instead of stale viewport coords.
  // We skip the first tick (id === 0) so this doesn't fight with ReactFlow's
  // initial `fitView` prop on mount.
  useEffect(() => {
    if (fitViewRequestId === 0) return;
    // Wait one frame so the newly-restored cells have a chance to render
    // before we measure their bounding box.
    const id = window.setTimeout(() => {
      actionsRef.current?.fitView({ duration: 350 });
    }, 100);
    return () => window.clearTimeout(id);
  }, [fitViewRequestId]);

  return (
    <div ref={wrapperRef} className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onNodeDrag={onNodeDrag}
        onNodeDragStop={onNodeDragStop}
        onNodeContextMenu={onNodeContextMenu}
        onPaneContextMenu={onPaneContextMenu}
        onPaneClick={closeMenu}
        onNodeClick={closeMenu}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.2, maxZoom: 1 }}
        minZoom={0.1}
        maxZoom={2}
        deleteKeyCode={null}
        zoomOnScroll={false}
        panOnScroll={false}
        zoomOnPinch
      >
        <ReactFlowBridge actionsRef={actionsRef} />
        <Panel position="top-right" className="!m-0">
          <CanvasToolbar />
        </Panel>
        <Panel position="top-center" className="!m-0">
          <FocusChainHUD />
        </Panel>
        <Panel position="bottom-right" className="!m-3">
          <GraphMiniMap />
        </Panel>
      </ReactFlow>

      {contextMenu &&
        createPortal(
          <>
            {/* Backdrop to close menu on outside click */}
            <div className="fixed inset-0 z-[9998]" onClick={closeMenu} />
            <div
              className="fixed z-[9999] bg-panel border border-border rounded-lg shadow-lg py-1 min-w-[180px] text-sm"
              style={{ left: contextMenu.x, top: contextMenu.y }}
              onClick={(e) => e.stopPropagation()}
            >
              {contextMenu.nodeId !== null ? (
                <>
                  <button
                    className="w-full px-3 py-1.5 text-left text-text hover:bg-panel2 transition-colors"
                    onClick={() => {
                      const rf = actionsRef.current;
                      const nodeId = contextMenu.nodeId!;
                      closeMenu();
                      if (rf) zoomToNode(rf, nodeId);
                    }}
                  >
                    Focus
                  </button>
                  <button
                    className="w-full px-3 py-1.5 text-left text-text hover:bg-panel2 transition-colors"
                    onClick={() => {
                      const rf = actionsRef.current;
                      const nodeId = contextMenu.nodeId!;
                      closeMenu();
                      centerAndAlign(nodeId);
                      setTimeout(() => {
                        if (rf) zoomToNode(rf, nodeId);
                      }, 80);
                    }}
                  >
                    Focus and Align
                  </button>
                  <div className="my-1 border-t border-border" />
                  <button
                    className="w-full px-3 py-1.5 text-left text-text hover:bg-panel2 transition-colors"
                    onClick={() => {
                      const nodeId = contextMenu.nodeId!;
                      closeMenu();
                      appendTextCell(nodeId);
                    }}
                  >
                    Add Comment
                  </button>
                </>
              ) : (
                <>
                  <button
                    className="w-full px-3 py-1.5 text-left text-text hover:bg-panel2 transition-colors"
                    onClick={() => {
                      closeMenu();
                      appendTextCell(null);
                    }}
                  >
                    Add Comment
                  </button>
                  <div className="my-1 border-t border-border" />
                  <button
                    className="w-full px-3 py-1.5 text-left text-text hover:bg-panel2 transition-colors"
                    onClick={() => {
                      closeMenu();
                      formatTree();
                      setTimeout(() => {
                        actionsRef.current?.fitView({ duration: 500 });
                      }, 80);
                    }}
                  >
                    Format Tree
                  </button>
                </>
              )}
            </div>
          </>,
          document.body,
        )}
    </div>
  );
}
