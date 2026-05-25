import { create } from "zustand";

type SidebarMode = "manipulation" | "visualization";

interface SidebarState {
  open: boolean;
  cellId: string | null;
  stateId: string | null;
  mode: SidebarMode | null;
  openManipulation: (cellId: string, stateId: string) => void;
  openVisualization: (cellId: string, stateId: string) => void;
  close: () => void;
}

export const useSidebarStore = create<SidebarState>((set) => ({
  open: false,
  cellId: null,
  stateId: null,
  mode: null,
  openManipulation: (cellId, stateId) => set({ open: true, cellId, stateId, mode: "manipulation" }),
  openVisualization: (cellId, stateId) =>
    set({ open: true, cellId, stateId, mode: "visualization" }),
  close: () => set({ open: false, cellId: null, stateId: null, mode: null }),
}));
