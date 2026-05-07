import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { CellData, TableCellData } from "@/api/types";

interface NotebookState {
  cells: CellData[];
  initNotebook: (root: TableCellData) => void;
  appendCellAfterIndex: (parentIndex: number, cell: CellData) => void;
  truncateFrom: (index: number) => void;
}

export const useNotebookStore = create<NotebookState>()(
  persist(
    (set) => ({
      cells: [],

      initNotebook: (root) => set({ cells: [root] }),

      appendCellAfterIndex: (parentIndex, cell) =>
        set((s) => ({
          cells: [...s.cells.slice(0, parentIndex + 1), cell],
        })),

      truncateFrom: (index) =>
        set((s) => ({ cells: s.cells.slice(0, index) })),
    }),
    {
      name: "va-notebook",
      // Only persist the cells array, not the action functions
      partialize: (s) => ({ cells: s.cells }),
    }
  )
);

if (import.meta.env.DEV) {
  (window as unknown as Record<string, unknown>).__notebookStore = useNotebookStore;
}
