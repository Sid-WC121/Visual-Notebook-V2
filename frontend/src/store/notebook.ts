import { create } from "zustand";
import { persist } from "zustand/middleware";
import { branchOp, executeFromState } from "@/api";
import type { CellData, CellMeta, ChartCellData, OpStep, TableCellData } from "@/types/notebook";

interface CascadeOptions {
  meta?: CellMeta;
  overwriteIndex?: number;
  preservedId?: string;
}

interface NotebookState {
  cells: CellData[];
  isCascading: boolean;
  cascadeError: string | null;
  lastAction: "append" | "update" | null;

  initNotebook: (root: TableCellData) => void;
  truncateFrom: (index: number) => void;

  applyChainAndCascade: (
    parentIndex: number,
    ops: OpStep[],
    options?: CascadeOptions,
  ) => Promise<void>;

  applyChainAfterChart: (chartIndex: number, chartId: string, ops: OpStep[]) => Promise<void>;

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
      lastAction: null,

      initNotebook: (root) =>
        set({ cells: [root], isCascading: false, cascadeError: null, lastAction: null }),

      truncateFrom: (index) => set((s) => ({ cells: s.cells.slice(0, index), lastAction: null })),

      applyChainAndCascade: async (parentIndex, ops, options) => {
        if (ops.length === 0) return;
        const cells = get().cells;
        const parent = cells[parentIndex];
        if (!parent) return;

        const parentStateId = parent.type === "table" ? parent.stateId : parent.sourceStateId;
        const parentLineage = parent.lineage;

        set({ isCascading: true, cascadeError: null });

        try {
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
            id: options?.preservedId || crypto.randomUUID(),
            type: "table",
            stateId: curState,
            description: lastDesc || ops[ops.length - 1].op_id,
            rowCount: lastCount,
            lineage: [...parentLineage, lastDesc || ops[ops.length - 1].op_id],
            opChain: ops,
            meta: options?.meta,
          };

          const sliceAt =
            options?.overwriteIndex !== undefined ? options.overwriteIndex + 1 : parentIndex + 1;
          const newCells: CellData[] = [...cells.slice(0, parentIndex + 1), inserted];

          let prevTableStateId = inserted.stateId;
          let prevTableLineage = inserted.lineage;

          for (let i = sliceAt; i < cells.length; i++) {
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
              if (!old.opId || !old.opParams) break;
              const r = await executeFromState(old.opId, old.opParams, prevTableStateId);
              if (r.kind !== "viz" || !r.spec) {
                throw new Error(`Could not re-render chart '${old.opId}'.`);
              }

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

          set({
            cells: newCells,
            isCascading: false,
            lastAction: get().lastAction === "update" ? "update" : "append",
          });
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg, lastAction: null });
        }
      },

      applyChainAfterChart: async (chartIndex, chartId, ops) => {
        const cells = get().cells;
        const next = cells[chartIndex + 1];
        const isUpdate = next?.type === "table" && next.meta?.fromChartId === chartId;

        set({ lastAction: "update" });
        await get().applyChainAndCascade(chartIndex, ops, {
          meta: { fromChartId: chartId },
          overwriteIndex: isUpdate ? chartIndex + 1 : undefined,
          preservedId: isUpdate ? next.id : undefined,
        });
      },

      appendChartCell: async (parentIndex, opId, params) => {
        const cells = get().cells;
        const parent = cells[parentIndex];
        if (!parent || parent.type !== "table") return;

        set({ isCascading: true, cascadeError: null, lastAction: null });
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

          set((s) => ({
            cells: [...s.cells.slice(0, parentIndex + 1), cell, ...s.cells.slice(parentIndex + 1)],
            isCascading: false,
            lastAction: "append",
          }));
        } catch (e) {
          const msg = e instanceof Error ? e.message : String(e);
          set({ isCascading: false, cascadeError: msg, lastAction: null });
        }
      },
    }),
    {
      name: "va-notebook",
      version: 3,
      migrate: (_persisted, _version) => ({ cells: [] }),
      partialize: (s) => ({ cells: s.cells }),
    },
  ),
);

if (import.meta.env.DEV) {
  (window as unknown as Record<string, unknown>).__notebookStore = useNotebookStore;
}
