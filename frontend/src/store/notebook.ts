import { create } from "zustand";
import { persist } from "zustand/middleware";
import { executeFromState } from "@/services/api";
import { applyChainAndCascade, type CascadeOptions } from "@/services/cascade";
import type {
  CellData,
  ChartCellData,
  NodePosition,
  OpStep,
  TableCellData,
  TimelineRange,
} from "@/types/notebook";

const TABLE_NODE_WIDTH = 920;
const NODE_HEIGHT = 560;
const H_GAP = 20;
// Vertical gap between rows on the grid. Has to be tall enough for the
// connecting arrow to be clearly visible — at 10px the bezier curve was
// being clipped by the marker arrowhead, which made edges look like just
// two disconnected dots in some screenshots.
const V_GAP = 120;

export const GRID = {
  cellW: TABLE_NODE_WIDTH + H_GAP,
  cellH: NODE_HEIGHT + V_GAP,
} as const;

// Slot column offset for child index i: 0, +1, -1, +2, -2, ...
function slotColOffset(i: number): number {
  if (i === 0) return 0;
  return (i % 2 === 1 ? 1 : -1) * Math.ceil(i / 2);
}

// Width (in grid columns) of a subtree rooted at nodeId
/** Return only data children (not text/comment cells) for tree layout. */
function dataChildren(cells: CellData[], nodeId: string): CellData[] {
  return cells.filter((c) => c.parentId === nodeId && c.type !== "text");
}

function subtreeWidth(cells: CellData[], nodeId: string): number {
  const children = dataChildren(cells, nodeId);
  if (children.length === 0) return 1;
  return children.reduce((sum, c) => sum + subtreeWidth(cells, c.id), 0);
}

// Lay out a subtree left-to-right, parent centered-ish above children (grid-aligned).
// leftX: leftmost available pixel (grid-aligned), baseY: Y pixel for this node.
// Writes into `positions`, returns total width used in grid columns.
function layoutSubtree(
  cells: CellData[],
  nodeId: string,
  leftX: number,
  baseY: number,
  positions: Map<string, NodePosition>,
): number {
  const children = dataChildren(cells, nodeId);
  if (children.length === 0) {
    positions.set(nodeId, { x: leftX, y: baseY });
    return 1;
  }
  let curX = leftX;
  for (const child of children) {
    const w = layoutSubtree(cells, child.id, curX, baseY + GRID.cellH, positions);
    curX += w * GRID.cellW;
  }
  const totalWidth = Math.round((curX - leftX) / GRID.cellW);
  // Place parent at the grid column closest to the center of its children's span
  const nodeX = leftX + Math.floor((totalWidth - 1) / 2) * GRID.cellW;
  positions.set(nodeId, { x: nodeX, y: baseY });
  return totalWidth;
}

export function nextChildPosition(
  cells: CellData[],
  parentId: string,
  _childType: "table" | "chart",
): NodePosition {
  const parent = cells.find((c) => c.id === parentId);
  if (!parent) return { x: 0, y: 0 };

  const parentCol = Math.round(parent.position.x / GRID.cellW);
  const childRow = Math.round(parent.position.y / GRID.cellH) + 1;

  // Build set of all currently occupied (col, row) slots — ignore text cells
  const occupied = new Set(
    cells
      .filter((c) => c.type !== "text")
      .map(
        (c) => `${Math.round(c.position.x / GRID.cellW)},${Math.round(c.position.y / GRID.cellH)}`,
      ),
  );

  // Scan slots in order (center, right, left, …) and return the first free one
  for (let i = 0; ; i++) {
    const col = parentCol + slotColOffset(i);
    if (!occupied.has(`${col},${childRow}`)) {
      return { x: col * GRID.cellW, y: childRow * GRID.cellH };
    }
  }
}

interface NotebookState {
  cells: CellData[];
  isCascading: boolean;
  cascadeError: string | null;

  initNotebook: (root: TableCellData) => void;
  restoreNotebook: (cells: CellData[]) => void;
  deleteSubtree: (nodeId: string) => void;
  updateNodePosition: (nodeId: string, position: NodePosition) => void;

  applyChainAndCascade: (
    parentId: string,
    ops: OpStep[],
    options?: CascadeOptions,
  ) => Promise<void>;

  applyChainAfterChart: (chartId: string, ops: OpStep[]) => Promise<void>;

  appendChartCell: (
    parentId: string,
    opId: string,
    params: Record<string, unknown>,
  ) => Promise<void>;

  appendTextCell: (parentId: string | null) => void;
  updateCell: (cellId: string, patch: Record<string, unknown>) => void;

  setChartTimelineRange: (cellId: string, range: TimelineRange | null) => void;

  formatTree: () => void;
  centerAndAlign: (nodeId: string) => void;
}

export const useNotebookStore = create<NotebookState>()(
  persist(
    (set, get) => ({
      cells: [],
      isCascading: false,
      cascadeError: null,

      initNotebook: (root) => set({ cells: [root], isCascading: false, cascadeError: null }),

      restoreNotebook: (cells) => set({ cells, isCascading: false, cascadeError: null }),

      deleteSubtree: (nodeId) => {
        const cells = get().cells;
        const toDelete = new Set<string>();
        const queue = [nodeId];
        while (queue.length > 0) {
          const id = queue.shift()!;
          toDelete.add(id);
          cells.filter((c) => c.parentId === id).forEach((c) => queue.push(c.id));
        }
        set({ cells: cells.filter((c) => !toDelete.has(c.id)) });
      },

      updateNodePosition: (nodeId, position) =>
        set((s) => ({
          cells: s.cells.map((c) => (c.id === nodeId ? { ...c, position } : c)),
        })),

      applyChainAndCascade: async (parentId, ops, options) => {
        if (ops.length === 0) return;
        set({ isCascading: true, cascadeError: null });
        try {
          const newCells = await applyChainAndCascade(get().cells, parentId, ops, options);
          set({ cells: newCells, isCascading: false });
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg });
        }
      },

      applyChainAfterChart: async (chartId, ops) => {
        const cells = get().cells;
        const chart = cells.find((c) => c.id === chartId);
        if (!chart) return;

        // Find existing filtered child created by this chart
        const existingFiltered = cells.find(
          (c) => c.type === "table" && c.meta?.fromChartId === chartId,
        ) as TableCellData | undefined;

        set({ isCascading: true, cascadeError: null });
        try {
          // The filtered table is a child of the chart (not a sibling).
          // cascade.ts handles chart parents via sourceStateId.
          const newCells = await applyChainAndCascade(get().cells, chartId, ops, {
            meta: { fromChartId: chartId },
            overwriteId: existingFiltered?.id,
            preservedId: existingFiltered?.id,
          });
          set({ cells: newCells, isCascading: false });
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg });
        }
      },

      appendChartCell: async (parentId, opId, params) => {
        const cells = get().cells;
        const parent = cells.find((c) => c.id === parentId);
        if (!parent || parent.type === "text") return;

        const stateId = parent.type === "table" ? parent.stateId : parent.sourceStateId;
        if (!stateId) return;

        set({ isCascading: true, cascadeError: null });
        try {
          const r = await executeFromState(opId, params, stateId);
          if (r.kind !== "viz" || !r.spec) {
            throw new Error("Backend did not return a chart spec.");
          }
          const stepDesc = `${opId.replace(/^viz_/, "")}: ${
            Object.values(params).filter(Boolean).join(", ") || "—"
          }`;

          const baseLineage =
            parent.type === "table" ? parent.lineage : parent.lineage.slice(0, -1);

          const position = nextChildPosition(cells, parentId, "chart");

          const cell: ChartCellData = {
            id: crypto.randomUUID(),
            type: "chart",
            opId,
            opParams: params,
            spec: r.spec,
            sourceStateId: stateId,
            lineage: [...baseLineage, stepDesc],
            position,
            parentId,
          };

          set((s) => ({ cells: [...s.cells, cell], isCascading: false }));
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg });
        }
      },

      appendTextCell: (parentId) => {
        const cells = get().cells;
        let position: NodePosition;
        if (parentId) {
          const parent = cells.find((c) => c.id === parentId);
          position = parent
            ? { x: parent.position.x + 340, y: parent.position.y + 30 }
            : { x: 100, y: 100 };
        } else {
          // Find a free spot
          const maxX = cells.length > 0 ? Math.max(...cells.map((c) => c.position.x)) : 0;
          position = { x: maxX + 340, y: 100 };
        }
        const cell: import("@/types/notebook").TextCellData = {
          id: crypto.randomUUID(),
          type: "text",
          content: "",
          width: 320,
          height: 160,
          position,
          parentId,
        };
        set((s) => ({ cells: [...s.cells, cell] }));
      },

      updateCell: (cellId, patch) =>
        set((s) => ({
          cells: s.cells.map((c) => (c.id === cellId ? { ...c, ...patch } : c)),
        })),

      setChartTimelineRange: (cellId, range) =>
        set((s) => ({
          cells: s.cells.map((cell) =>
            cell.type === "chart" && cell.id === cellId ? { ...cell, timelineRange: range } : cell,
          ),
        })),

      formatTree: () => {
        const cells = get().cells;
        const roots = cells.filter((c) => c.parentId === null);
        const positions = new Map<string, NodePosition>();
        for (const root of roots) {
          const rootX = Math.round(root.position.x / GRID.cellW) * GRID.cellW;
          const rootY = Math.round(root.position.y / GRID.cellH) * GRID.cellH;
          const tw = subtreeWidth(cells, root.id);
          // leftX so that layoutSubtree places the root exactly at rootX
          const leftX = rootX - Math.floor((tw - 1) / 2) * GRID.cellW;
          layoutSubtree(cells, root.id, leftX, rootY, positions);
        }
        set((s) => ({
          cells: s.cells.map((c) => {
            const pos = positions.get(c.id);
            return pos ? { ...c, position: pos } : c;
          }),
        }));
      },

      centerAndAlign: (nodeId) => {
        const cells = get().cells;
        const target = cells.find((c) => c.id === nodeId);
        if (!target) return;

        // Walk up to collect ancestor chain [root, ..., parent]
        const ancestors: CellData[] = [];
        let cur: CellData = target;
        while (cur.parentId !== null) {
          const parent = cells.find((c) => c.id === cur.parentId);
          if (!parent) break;
          ancestors.unshift(parent);
          cur = parent;
        }

        const spineX = target.position.x;
        const targetY = target.position.y;
        const positions = new Map<string, NodePosition>();

        // Stack ancestors directly above target at equal vertical spacing
        ancestors.forEach((anc, i) => {
          positions.set(anc.id, {
            x: spineX,
            y: targetY + (i - ancestors.length) * GRID.cellH,
          });
        });

        // Re-layout target's full subtree centered on spineX
        const tw = subtreeWidth(cells, nodeId);
        const leftX = spineX - Math.floor((tw - 1) / 2) * GRID.cellW;
        layoutSubtree(cells, nodeId, leftX, targetY, positions);

        set((s) => ({
          cells: s.cells.map((c) => {
            const pos = positions.get(c.id);
            return pos ? { ...c, position: pos } : c;
          }),
        }));
      },
    }),
    {
      name: "va-notebook",
      version: 4,
      migrate: (_persisted, _version) => ({ cells: [] }),
      partialize: (s) => ({ cells: s.cells }),
    },
  ),
);

if (import.meta.env.DEV) {
  (window as unknown as Record<string, unknown>).__notebookStore = useNotebookStore;
}
