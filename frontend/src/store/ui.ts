import { create } from "zustand";

import type { OperationDef } from "@/api/types";

export interface SlotMap {
  [slotName: string]: { column: string; type: string };
}

export interface ExtraMap {
  [name: string]: number | string;
}

interface UIState {
  // Dialog
  dialogOp: OperationDef | null;
  openDialog: (op: OperationDef) => void;
  closeDialog: () => void;

  // Error toast
  errorMessage: string | null;
  setError: (msg: string | null) => void;

  // General-purpose toast
  toastMessage: { text: string; kind: "warn" | "info" } | null;
  setToast: (msg: { text: string; kind: "warn" | "info" } | null) => void;

  // Viz panel state (shared across cells — only one viz panel open at a time)
  vizCellId: string | null;
  chartTypeId: string;
  slots: SlotMap;
  extras: ExtraMap;
  openVizPanel: (cellId: string, chartTypeId?: string) => void;
  closeVizPanel: () => void;
  setChartTypeId: (id: string) => void;
  setSlot: (name: string, column: string, type: string) => void;
  clearSlot: (name: string) => void;
  setExtra: (name: string, value: number | string) => void;
  setExtras: (e: ExtraMap) => void;
}

export const useUIStore = create<UIState>((set) => ({
  dialogOp: null,
  openDialog: (op) => set({ dialogOp: op }),
  closeDialog: () => set({ dialogOp: null }),

  errorMessage: null,
  setError: (msg) => set({ errorMessage: msg }),

  toastMessage: null,
  setToast: (msg) => set({ toastMessage: msg }),

  vizCellId: null,
  chartTypeId: "viz_histogram",
  slots: {},
  extras: {},
  openVizPanel: (cellId, chartTypeId) =>
    set({ vizCellId: cellId, slots: {}, extras: {}, ...(chartTypeId ? { chartTypeId } : {}) }),
  closeVizPanel: () => set({ vizCellId: null, slots: {}, extras: {} }),
  setChartTypeId: (id) => set({ chartTypeId: id, slots: {}, extras: {} }),
  setSlot: (name, column, type) =>
    set((s) => ({ slots: { ...s.slots, [name]: { column, type } } })),
  clearSlot: (name) =>
    set((s) => {
      const next = { ...s.slots };
      delete next[name];
      return { slots: next };
    }),
  setExtra: (name, value) =>
    set((s) => ({ extras: { ...s.extras, [name]: value } })),
  setExtras: (e) => set({ extras: e }),
}));

if (import.meta.env.DEV) {
  (window as unknown as Record<string, unknown>).__uiStore = useUIStore;
}
