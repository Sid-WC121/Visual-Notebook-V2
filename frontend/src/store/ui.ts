/**
 * Zustand UI store — only client-side state. Server state is owned by
 * TanStack Query (schema, preview, etc.). What lives here:
 *
 * - which dialog is currently open and its op id
 * - chart-builder selections (chart type, slot column assignments, extras)
 * - last rendered chart spec (for the canvas)
 * - last error (toast)
 */
import { create } from "zustand";

import type { OperationDef } from "@/api/types";

export type ChartSpec = Record<string, unknown> | null;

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

  // Chart builder
  chartTypeId: string;
  setChartTypeId: (id: string) => void;
  slots: SlotMap;
  setSlot: (name: string, column: string, type: string) => void;
  clearSlot: (name: string) => void;
  resetSlots: () => void;
  extras: ExtraMap;
  setExtra: (name: string, value: number | string) => void;
  setExtras: (e: ExtraMap) => void;

  // Chart canvas
  currentChart: ChartSpec;
  setCurrentChart: (spec: ChartSpec) => void;

  // Error toast
  errorMessage: string | null;
  setError: (msg: string | null) => void;
}

export const useUIStore = create<UIState>((set) => ({
  dialogOp: null,
  openDialog: (op) => set({ dialogOp: op }),
  closeDialog: () => set({ dialogOp: null }),

  chartTypeId: "viz_histogram",
  setChartTypeId: (id) => set({ chartTypeId: id, slots: {}, extras: {} }),
  slots: {},
  setSlot: (name, column, type) =>
    set((s) => ({ slots: { ...s.slots, [name]: { column, type } } })),
  clearSlot: (name) =>
    set((s) => {
      const next = { ...s.slots };
      delete next[name];
      return { slots: next };
    }),
  resetSlots: () => set({ slots: {}, extras: {} }),
  extras: {},
  setExtra: (name, value) =>
    set((s) => ({ extras: { ...s.extras, [name]: value } })),
  setExtras: (e) => set({ extras: e }),

  currentChart: null,
  setCurrentChart: (spec) => set({ currentChart: spec }),

  errorMessage: null,
  setError: (msg) => set({ errorMessage: msg }),
}));
