import { create } from "zustand";

/**
 * Ephemeral UI state that doesn't belong in `notebookStore` (it's not
 * persisted) and isn't sidebar/viz-specific. Currently used for the
 * "focus chain" notebook-scroll mode and the floating sidebar geometry.
 */

interface UiState {
  // ---- Focus-chain notebook scroll ----
  /** Cell IDs in the chain the user is currently scrolling through (root→leaf). */
  focusedChain: string[];
  /** Index of the cell currently centred in the viewport. */
  focusedIndex: number;

  enterFocusChain: (chain: string[], startIndex: number) => void;
  setFocusIndex: (index: number) => void;
  exitFocusChain: () => void;

  // ---- Floating sidebar geometry ----
  sidebarPosition: { x: number; y: number };
  sidebarCollapsed: boolean;
  setSidebarPosition: (pos: { x: number; y: number }) => void;
  toggleSidebarCollapsed: () => void;

  // ---- Fit-view request counter ----
  /**
   * Monotonically increases whenever code outside the canvas (e.g. notebook
   * import) wants the canvas to recenter on the current cells. The canvas
   * watches this in an effect; each increment triggers one `fitView()` call.
   */
  fitViewRequestId: number;
  requestFitView: () => void;
}

const DEFAULT_SIDEBAR_POS = { x: 24, y: 80 };

export const useUiStore = create<UiState>((set) => ({
  focusedChain: [],
  focusedIndex: 0,

  enterFocusChain: (chain, startIndex) =>
    set({ focusedChain: chain, focusedIndex: Math.max(0, Math.min(startIndex, chain.length - 1)) }),
  setFocusIndex: (index) =>
    set((s) => ({
      focusedIndex: Math.max(0, Math.min(index, s.focusedChain.length - 1)),
    })),
  exitFocusChain: () => set({ focusedChain: [], focusedIndex: 0 }),

  sidebarPosition: DEFAULT_SIDEBAR_POS,
  sidebarCollapsed: false,
  setSidebarPosition: (pos) => set({ sidebarPosition: pos }),
  toggleSidebarCollapsed: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),

  fitViewRequestId: 0,
  requestFitView: () => set((s) => ({ fitViewRequestId: s.fitViewRequestId + 1 })),
}));
