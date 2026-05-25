import { useCallback } from "react";
import { useNotebookStore } from "@/store/notebook";
import { useUiStore } from "@/store/ui";
import { useCanvasActions } from "@/hooks/useCanvasActions";
import type { CellData } from "@/types/notebook";

/**
 * Build the longest "linear chain" passing through a node:
 *   root → … → parent → THIS → only-child → only-grand-child → …
 *
 * Walks up while there's a parent, walks down while each node has exactly
 * one child (so we don't fork into multiple branches). Returns the chain
 * top-to-bottom and the index of the starting node within it.
 */
function buildChain(cells: CellData[], cellId: string): { chain: string[]; index: number } {
  const byId = new Map(cells.map((c) => [c.id, c]));
  const childrenOf = (id: string) => cells.filter((c) => c.parentId === id);

  // Walk up
  const upward: string[] = [];
  let cur: CellData | undefined = byId.get(cellId);
  while (cur && cur.parentId) {
    const parent = byId.get(cur.parentId);
    if (!parent) break;
    upward.unshift(parent.id);
    cur = parent;
  }

  // Walk down — follow single-child chains
  const downward: string[] = [];
  let walker = byId.get(cellId);
  while (walker) {
    const children = childrenOf(walker.id);
    if (children.length !== 1) break;
    downward.push(children[0].id);
    walker = children[0];
  }

  const chain = [...upward, cellId, ...downward];
  return { chain, index: upward.length };
}

/**
 * `enter(cellId)` puts the user in notebook-scroll mode anchored on a cell.
 * Caller is responsible for wiring the actual wheel listener (lives in
 * WhiteboardCanvas because that's where ReactFlow swallows wheel events).
 */
export function useFocusChain() {
  const cells = useNotebookStore((s) => s.cells);
  const { enterFocusChain, exitFocusChain, setFocusIndex } = useUiStore();
  const { focusNode } = useCanvasActions();

  const enter = useCallback(
    (cellId: string) => {
      const { chain, index } = buildChain(cells, cellId);
      if (chain.length <= 1) {
        // Single-node "chain" — no point in entering scroll mode.
        return;
      }
      enterFocusChain(chain, index);
      setTimeout(() => focusNode(chain[index]), 50);
    },
    [cells, enterFocusChain, focusNode],
  );

  const goTo = useCallback(
    (index: number, chain: string[]) => {
      const clamped = Math.max(0, Math.min(index, chain.length - 1));
      setFocusIndex(clamped);
      focusNode(chain[clamped]);
    },
    [setFocusIndex, focusNode],
  );

  return { enter, exit: exitFocusChain, goTo };
}
