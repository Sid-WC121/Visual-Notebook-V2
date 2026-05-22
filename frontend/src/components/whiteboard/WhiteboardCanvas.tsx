import { useCallback, useState } from "react";
import {
  ReactFlow,
  Controls,
  MiniMap,
  MarkerType,
  type Node,
  type Edge,
  type NodeChange,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useNotebookStore, GRID } from "@/store/notebook";
import { TableNode } from "@/components/whiteboard/nodes/TableNode";
import { ChartNode } from "@/components/whiteboard/nodes/ChartNode";
import { GhostNode } from "@/components/whiteboard/nodes/GhostNode";
import type { CellData } from "@/types/notebook";

const GHOST_ID = "__drag-ghost__";

const nodeTypes = {
  tableNode: TableNode,
  chartNode: ChartNode,
  ghostNode: GhostNode,
};

function cellsToNodes(cells: CellData[]): Node[] {
  return cells.map((cell) => ({
    id: cell.id,
    type: cell.type === "table" ? "tableNode" : "chartNode",
    position: cell.position,
    data: cell as unknown as Record<string, unknown>,
    dragHandle: undefined,
  }));
}

function cellsToEdges(cells: CellData[]): Edge[] {
  return cells
    .filter((c) => c.parentId !== null)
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
        type: "bezier",
        style: { stroke: "#94a3b8", strokeWidth: 2 },
        markerEnd: { type: MarkerType.ArrowClosed, color: "#94a3b8", width: 16, height: 16 },
        animated: false,
      };
    });
}

export function WhiteboardCanvas() {
  const cells = useNotebookStore((s) => s.cells);
  const updateNodePosition = useNotebookStore((s) => s.updateNodePosition);
  const [ghostPos, setGhostPos] = useState<{ x: number; y: number } | null>(null);
  const [dragPos, setDragPos] = useState<{ id: string; x: number; y: number } | null>(null);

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

  const onNodeDrag = useCallback(
    (_: React.MouseEvent, node: Node) => {
      if (node.id === GHOST_ID) return;
      setDragPos({ id: node.id, x: node.position.x, y: node.position.y });
      const tx = Math.round(node.position.x / GRID.cellW) * GRID.cellW;
      const ty = Math.round(node.position.y / GRID.cellH) * GRID.cellH;
      setGhostPos({ x: tx, y: ty });
    },
    [],
  );

  const onNodeDragStop = useCallback(() => {
    setGhostPos(null);
    setDragPos(null);
  }, []);

  return (
    <div className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onNodeDrag={onNodeDrag}
        onNodeDragStop={onNodeDragStop}
        nodeTypes={nodeTypes}
        fitView
        fitViewOptions={{ padding: 0.2, maxZoom: 1 }}
        minZoom={0.1}
        maxZoom={2}
        deleteKeyCode={null}
      >
        <Controls position="bottom-left" />
        <MiniMap
          position="bottom-right"
          nodeColor={(node) => {
            if (node.type === "ghostNode") return "transparent";
            if (node.type === "chartNode") return "#d8b4fe";
            const data = node.data as unknown as CellData;
            if (data && "parentId" in data && data.parentId === null) return "#93c5fd";
            return "#6ee7b7";
          }}
          maskColor="rgba(241,245,249,0.7)"
        />
      </ReactFlow>
    </div>
  );
}
