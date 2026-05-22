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
const V_GAP = 10;

export const GRID = {
  cellW: TABLE_NODE_WIDTH + H_GAP,
  cellH: NODE_HEIGHT + V_GAP,
} as const;

export function nextChildPosition(
  cells: CellData[],
  parentId: string,
  _childType: "table" | "chart",
): NodePosition {
  const parent = cells.find((c) => c.id === parentId);
  if (!parent) return { x: 0, y: 0 };

  // All children (table and chart) share the same row and the same
  // balanced left/right spread: n=0→center, n=1→right, n=2→left, …
  const n = cells.filter((c) => c.parentId === parentId).length;
  const step = TABLE_NODE_WIDTH + H_GAP;
  let offsetX = 0;
  if (n > 0) {
    const direction = n % 2 === 1 ? 1 : -1;
    offsetX = direction * Math.ceil(n / 2) * step;
  }
  return {
    x: parent.position.x + offsetX,
    y: parent.position.y + NODE_HEIGHT + V_GAP,
  };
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

  setChartTimelineRange: (cellId: string, range: TimelineRange | null) => void;
}

export const useNotebookStore = create<NotebookState>()(
  persist(
    (set, get) => ({
      cells: [],
      isCascading: false,
      cascadeError: null,

      initNotebook: (root) =>
        set({ cells: [root], isCascading: false, cascadeError: null }),

      restoreNotebook: (cells) =>
        set({ cells, isCascading: false, cascadeError: null }),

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
        if (!parent) return;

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

      setChartTimelineRange: (cellId, range) =>
        set((s) => ({
          cells: s.cells.map((cell) =>
            cell.type === "chart" && cell.id === cellId ? { ...cell, timelineRange: range } : cell,
          ),
        })),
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
