import { useCallback } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
  type NodeChange,
  BackgroundVariant,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useNotebookStore, GRID } from "@/store/notebook";
import { TableNode } from "@/components/whiteboard/nodes/TableNode";
import { ChartNode } from "@/components/whiteboard/nodes/ChartNode";
import type { CellData } from "@/types/notebook";

const nodeTypes = {
  tableNode: TableNode,
  chartNode: ChartNode,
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
    .map((c) => ({
      id: `e-${c.parentId}-${c.id}`,
      source: c.parentId!,
      target: c.id,
      type: "smoothstep",
      style: { strokeDasharray: "6 3", stroke: "#94a3b8", strokeWidth: 2 },
      animated: false,
    }));
}

export function WhiteboardCanvas() {
  const cells = useNotebookStore((s) => s.cells);
  const updateNodePosition = useNotebookStore((s) => s.updateNodePosition);

  const nodes = cellsToNodes(cells);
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
            updateNodePosition(change.id, { x, y });
          }
          // If occupied: store not updated → node reverts to its previous position on next render
        }
      }
    },
    [updateNodePosition, cells],
  );

  return (
    <div className="w-full h-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        nodeTypes={nodeTypes}
        snapToGrid={true}
        snapGrid={[GRID.cellW, GRID.cellH]}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        minZoom={0.1}
        maxZoom={2}
        deleteKeyCode={null}
      >
        <Background
          variant={BackgroundVariant.Lines}
          gap={[GRID.cellW, GRID.cellH]}
          color="#e2e8f0"
          lineWidth={1}
        />
        <Controls position="bottom-left" />
        <MiniMap
          position="bottom-right"
          nodeColor={(node) => {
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
