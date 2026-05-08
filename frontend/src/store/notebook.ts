import { create } from "zustand";
import { persist } from "zustand/middleware";

import { branchOp, executeFromState } from "@/api/client";
import type {
  CellData,
  CellMeta,
  ChartCellData,
  OpStep,
  TableCellData,
} from "@/api/types";

interface CascadeOptions {
  /** Optional metadata to stamp on the inserted cell. */
  meta?: CellMeta;
}

interface NotebookState {
  cells: CellData[];
  /** True while a rebase is in flight; UI uses it to disable buttons. */
  isCascading: boolean;
  /** Last error from a cascade — null when none. */
  cascadeError: string | null;

  initNotebook: (root: TableCellData) => void;
  truncateFrom: (index: number) => void;

  /**
   * Apply a chain of ops on top of the cell at `parentIndex` and **cascade**:
   * the resulting table cell is inserted at `parentIndex + 1`, and every
   * existing downstream cell is rebased on the new chain.
   *
   *   - downstream table cells replay their `opChain` via `/branch`
   *   - downstream chart cells re-render their viz via `/execute`
   *
   * If a re-apply fails (typically because the new chain dropped a column
   * the cell depended on) the cascade halts and the offending cell + the
   * tail of the notebook are removed.
   */
  applyChainAndCascade: (
    parentIndex: number,
    ops: OpStep[],
    options?: CascadeOptions,
  ) => Promise<void>;

  /**
   * Apply a chain produced by an interactive click on a chart. If the
   * cell immediately after the chart is itself a chart-driven filter
   * from the SAME chart, it is **replaced** (not stacked) — this gives
   * histogram bins / bar bars / scatter brushes a "live filter" feel
   * instead of accumulating contradictory filters.
   * Subsequent downstream cells still cascade-rebase as usual.
   */
  applyChainAfterChart: (
    chartIndex: number,
    chartId: string,
    ops: OpStep[],
  ) => Promise<void>;

  /**
   * Append a chart cell after `parentIndex`. Charts are leaves, so no
   * cascade is needed; existing downstream cells are preserved unchanged.
   */
  appendChartCell: (
    parentIndex: number,
    opId: string,
    params: Record<string, unknown>,
  ) => Promise<void>;
}

export const useNotebookStore = create<NotebookState>()(
  persist(
    (set, get) => ({
      cells: [],
      isCascading: false,
      cascadeError: null,

      initNotebook: (root) =>
        set({ cells: [root], isCascading: false, cascadeError: null }),

      truncateFrom: (index) =>
        set((s) => ({ cells: s.cells.slice(0, index) })),

      applyChainAndCascade: async (parentIndex, ops, options) => {
        if (ops.length === 0) return;
        const cells = get().cells;
        const parent = cells[parentIndex];
        if (!parent) return;

        // Both table and chart cells expose a "previous state" the new chain
        // can be applied on top of. For tables it's `stateId` (the cell's
        // own state); for charts it's `sourceStateId` (the table the chart
        // was rendered from, since charts don't advance state).
        const parentStateId =
          parent.type === "table" ? parent.stateId : parent.sourceStateId;
        const parentLineage = parent.lineage;

        set({ isCascading: true, cascadeError: null });

        try {
          // 1. Run the new chain on top of the parent state.
          let curState = parentStateId;
          let lastDesc = "";
          let lastCount = 0;
          for (const step of ops) {
            const r = await branchOp(curState, step.op_id, step.params);
            if (r.kind !== "data" || !r.state_id) {
              throw new Error("Backend did not return a new state.");
            }
            curState = r.state_id;
            lastDesc = r.description ?? lastDesc;
            lastCount = r.count ?? lastCount;
          }

          const inserted: TableCellData = {
            id: crypto.randomUUID(),
            type: "table",
            stateId: curState,
            description: lastDesc || ops[ops.length - 1].op_id,
            rowCount: lastCount,
            lineage: [...parentLineage, lastDesc || ops[ops.length - 1].op_id],
            opChain: ops,
            meta: options?.meta,
          };

          // 2. Rebase every downstream cell.
          const newCells: CellData[] = [
            ...cells.slice(0, parentIndex + 1),
            inserted,
          ];

          let prevTableStateId = inserted.stateId;
          let prevTableLineage = inserted.lineage;

          for (let i = parentIndex + 1; i < cells.length; i++) {
            const old = cells[i];

            if (old.type === "table") {
              if (!old.opChain || old.opChain.length === 0) break;
              let stateId = prevTableStateId;
              let desc = "";
              let count = 0;
              for (const step of old.opChain) {
                const r = await branchOp(stateId, step.op_id, step.params);
                if (r.kind !== "data" || !r.state_id) {
                  throw new Error(`Could not rebase '${step.op_id}'.`);
                }
                stateId = r.state_id;
                desc = r.description ?? desc;
                count = r.count ?? count;
              }
              const updated: TableCellData = {
                id: old.id,
                type: "table",
                stateId,
                description: desc || old.description,
                rowCount: count,
                lineage: [...prevTableLineage, desc || old.description],
                opChain: old.opChain,
                meta: old.meta,
              };
              newCells.push(updated);
              prevTableStateId = updated.stateId;
              prevTableLineage = updated.lineage;
            } else {
              // chart — re-execute against the new previous-table state
              if (!old.opId || !old.opParams) break;
              const r = await executeFromState(
                old.opId,
                old.opParams,
                prevTableStateId,
              );
              if (r.kind !== "viz" || !r.spec) {
                throw new Error(`Could not re-render chart '${old.opId}'.`);
              }
              // Preserve the chart's own step description (last lineage tag).
              const ownStep = old.lineage[old.lineage.length - 1] ?? "";
              const updated: ChartCellData = {
                id: old.id,
                type: "chart",
                opId: old.opId,
                opParams: old.opParams,
                spec: r.spec,
                sourceStateId: prevTableStateId,
                lineage: [...prevTableLineage, ownStep],
              };
              newCells.push(updated);
            }
          }

          set({ cells: newCells, isCascading: false });
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg });
        }
      },

      applyChainAfterChart: async (chartIndex, chartId, ops) => {
        // If the cell immediately after the chart was itself produced by
        // an interactive click on this same chart, drop it before applying
        // the new chain — the user clearly meant to *swap* the bin/range
        // selection, not stack a contradictory filter on top of it.
        const cells = get().cells;
        const next = cells[chartIndex + 1];
        if (
          next &&
          next.type === "table" &&
          next.meta?.fromChartId === chartId
        ) {
          set({
            cells: [
              ...cells.slice(0, chartIndex + 1),
              ...cells.slice(chartIndex + 2),
            ],
          });
        }
        await get().applyChainAndCascade(chartIndex, ops, {
          meta: { fromChartId: chartId },
        });
      },

      appendChartCell: async (parentIndex, opId, params) => {
        const cells = get().cells;
        const parent = cells[parentIndex];
        if (!parent || parent.type !== "table") return;

        set({ isCascading: true, cascadeError: null });
        try {
          const r = await executeFromState(opId, params, parent.stateId);
          if (r.kind !== "viz" || !r.spec) {
            throw new Error("Backend did not return a chart spec.");
          }
          const stepDesc = `${opId.replace(/^viz_/, "")}: ${
            Object.values(params).filter(Boolean).join(", ") || "—"
          }`;
          const cell: ChartCellData = {
            id: crypto.randomUUID(),
            type: "chart",
            opId,
            opParams: params,
            spec: r.spec,
            sourceStateId: parent.stateId,
            lineage: [...parent.lineage, stepDesc],
          };
          // Insert (don't truncate) — the chart sits between parent and the
          // existing tail of the notebook, since charts are leaves and don't
          // change anyone else's state.
          set((s) => ({
            cells: [
              ...s.cells.slice(0, parentIndex + 1),
              cell,
              ...s.cells.slice(parentIndex + 1),
            ],
            isCascading: false,
          }));
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg });
        }
      },
    }),
    {
      name: "va-notebook",
      version: 3, // v3: cells now carry `opChain` for cascading rebases.
      migrate: (_persisted, _version) => ({ cells: [] }),
      partialize: (s) => ({ cells: s.cells }),
    },
  ),
);

if (import.meta.env.DEV) {
  (window as unknown as Record<string, unknown>).__notebookStore = useNotebookStore;
}
