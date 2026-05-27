import { branchOp, executeFromState } from "@/services/api";
import { nextChildPosition } from "@/store/notebook";
import type { CellData, CellMeta, ChartCellData, OpStep, TableCellData } from "@/types/notebook";

export interface CascadeOptions {
  meta?: CellMeta;
  overwriteId?: string;
  preservedId?: string;
  parentIdOverride?: string;
}

export async function applyChainAndCascade(
  currentCells: CellData[],
  parentId: string,
  ops: OpStep[],
  options?: CascadeOptions,
): Promise<CellData[]> {
  const effectiveParentId = options?.parentIdOverride ?? parentId;
  const parent = currentCells.find((c) => c.id === effectiveParentId);
  if (!parent || parent.type === "text") return currentCells;

  const parentStateId = parent.type === "table" ? parent.stateId : parent.sourceStateId;
  const parentLineage = parent.lineage;

  // Execute operation chain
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

  const insertedId = options?.preservedId ?? crypto.randomUUID();

  // If overwriting an existing node, keep its position; otherwise compute new position
  const existingNode = options?.overwriteId
    ? currentCells.find((c) => c.id === options.overwriteId)
    : undefined;

  const position =
    existingNode?.position ?? nextChildPosition(currentCells, effectiveParentId, "table");

  const inserted: TableCellData = {
    id: insertedId,
    type: "table",
    stateId: curState,
    description: lastDesc || ops[ops.length - 1].op_id,
    rowCount: lastCount,
    lineage: [...parentLineage, lastDesc || ops[ops.length - 1].op_id],
    opChain: ops,
    meta: options?.meta,
    position,
    parentId: effectiveParentId,
  };

  // Replace or append the new node
  let newCells: CellData[];
  if (options?.overwriteId) {
    newCells = currentCells.map((c) => (c.id === options.overwriteId ? inserted : c));
  } else {
    newCells = [...currentCells, inserted];
  }

  // Rebase descendants of the inserted node (only relevant when overwriting)
  if (options?.overwriteId) {
    newCells = await rebaseDescendants(newCells, insertedId, curState, inserted.lineage);
  }

  return newCells;
}

async function rebaseDescendants(
  cells: CellData[],
  rootId: string,
  newParentStateId: string,
  newParentLineage: string[],
): Promise<CellData[]> {
  const directChildren = cells.filter((c) => c.parentId === rootId);
  if (directChildren.length === 0) return cells;

  let result = [...cells];

  // Rebase chart children in parallel
  const chartChildren = directChildren.filter((c) => c.type === "chart") as ChartCellData[];
  if (chartChildren.length > 0) {
    const reRendered = await Promise.all(
      chartChildren.map((c) => executeFromState(c.opId, c.opParams, newParentStateId)),
    );
    reRendered.forEach((r, i) => {
      const original = chartChildren[i];
      if (r.kind === "viz" && r.spec) {
        const ownStep = original.lineage[original.lineage.length - 1] ?? "";
        const updated: ChartCellData = {
          ...original,
          spec: r.spec,
          sourceStateId: newParentStateId,
          lineage: [...newParentLineage, ownStep],
        };
        result = result.map((c) => (c.id === updated.id ? updated : c));
      }
    });
  }

  // Rebase table children sequentially (each has its own opChain)
  const tableChildren = directChildren.filter((c) => c.type === "table") as TableCellData[];
  for (const child of tableChildren) {
    if (!child.opChain || child.opChain.length === 0) continue;

    let stateId = newParentStateId;
    let desc = "";
    let count = 0;
    for (const step of child.opChain) {
      const r = await branchOp(stateId, step.op_id, step.params);
      if (r.kind !== "data" || !r.state_id) continue;
      stateId = r.state_id;
      desc = r.description ?? desc;
      count = r.count ?? count;
    }

    const updatedChild: TableCellData = {
      ...child,
      stateId,
      description: desc || child.description,
      rowCount: count,
      lineage: [...newParentLineage, desc || child.description],
    };
    result = result.map((c) => (c.id === updatedChild.id ? updatedChild : c));

    // Recurse into this child's subtree
    result = await rebaseDescendants(result, child.id, stateId, updatedChild.lineage);
  }

  return result;
}
