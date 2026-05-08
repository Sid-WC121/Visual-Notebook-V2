import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { http } from "./client";
import type {
  CellData,
  ChartCellData,
  ColumnStats,
  ExecuteResponse,
  HistoryResponse,
  OperationsCatalog,
  PreviewResponse,
  SchemaResponse,
  SessionInfo,
  TableCellData,
  UploadResponse,
} from "./types";
import { useNotebookStore } from "@/store/notebook";
import { useUIStore } from "@/store/ui";

// ── keys ──────────────────────────────────────────────────────────────
const K = {
  session: ["session"] as const,
  schema: (stateId?: string) => ["schema", stateId ?? "current"] as const,
  preview: (stateId: string, n: number, offset: number) =>
    ["preview", stateId, n, offset] as const,
  ops: ["operations"] as const,
  history: ["history"] as const,
  colStats: (col: string, stateId?: string) =>
    ["column-stats", col, stateId ?? "current"] as const,
};

// ── queries ───────────────────────────────────────────────────────────

export function useSession() {
  return useQuery({
    queryKey: K.session,
    queryFn: async (): Promise<SessionInfo> => {
      const { data } = await http.get<SessionInfo>("/session");
      return data;
    },
  });
}

export function useOperations() {
  return useQuery({
    queryKey: K.ops,
    queryFn: async (): Promise<OperationsCatalog> => {
      const { data } = await http.get<OperationsCatalog>("/operations");
      return data;
    },
    staleTime: Infinity,
  });
}

export function useSchema(stateId?: string) {
  return useQuery({
    queryKey: K.schema(stateId),
    enabled: !!stateId,
    queryFn: async (): Promise<SchemaResponse> => {
      const { data } = await http.get<SchemaResponse>("/schema", {
        params: stateId ? { state_id: stateId } : {},
      });
      return data;
    },
  });
}

export function usePreview(stateId: string, n = 50, offset = 0) {
  return useQuery({
    queryKey: K.preview(stateId, n, offset),
    enabled: !!stateId,
    queryFn: async (): Promise<PreviewResponse> => {
      const { data } = await http.get<PreviewResponse>("/preview", {
        params: { n, offset, state_id: stateId },
      });
      return data;
    },
    placeholderData: (prev) => prev,
  });
}

export function useHistory(enabled: boolean) {
  return useQuery({
    queryKey: K.history,
    enabled,
    queryFn: async (): Promise<HistoryResponse> => {
      const { data } = await http.get<HistoryResponse>("/history");
      return data;
    },
  });
}

export function useColumnStats(
  column: string | null,
  stateId?: string,
  enabled = true,
) {
  return useQuery({
    queryKey: K.colStats(column ?? "", stateId),
    enabled: !!column && enabled,
    queryFn: async (): Promise<ColumnStats> => {
      const { data } = await http.get<ColumnStats>("/column-stats", {
        params: { column, ...(stateId ? { state_id: stateId } : {}) },
      });
      return data;
    },
    staleTime: 60_000,
  });
}

// ── mutations ─────────────────────────────────────────────────────────

export function useUpload() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (file: File): Promise<UploadResponse> => {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await http.post<UploadResponse>("/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: K.session });
      qc.invalidateQueries({ queryKey: K.history });
    },
  });
}

export function useExecuteFrom() {
  return useMutation({
    mutationFn: async (req: {
      op_id: string;
      params: Record<string, unknown>;
      from_state_id?: string;
    }): Promise<ExecuteResponse> => {
      const { data } = await http.post<ExecuteResponse>("/execute", req);
      return data;
    },
  });
}

export function useBranchFrom() {
  return useMutation({
    mutationFn: async (req: {
      state_id: string;
      op_id: string;
      params: Record<string, unknown>;
    }): Promise<ExecuteResponse> => {
      const { data } = await http.post<ExecuteResponse>("/branch", req);
      return data;
    },
  });
}

export function useReset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await http.post("/reset");
    },
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}

export function useCascadeUpdate() {
  const replaceCellsFrom = useNotebookStore((s) => s.replaceCellsFrom);

  return useMutation({
    mutationFn: async ({
      cells,
      fromIndex,
      newEditedCell,
    }: {
      cells: CellData[];
      fromIndex: number;
      newEditedCell: TableCellData;
    }): Promise<void> => {
      const oldCell = cells[fromIndex] as TableCellData | undefined;

      const oldToNew: Record<string, string> = {};
      const updatedCells: CellData[] = [];

      // Map old stateId → new stateId (only if an existing cell is being replaced)
      if (oldCell) oldToNew[oldCell.stateId] = newEditedCell.stateId;
      updatedCells.push(newEditedCell);

      // Returns the lineage of an already-updated cell by its new stateId, so
      // downstream cells can rebuild their full lineage from their parent's current one.
      const getParentLineage = (parentStateId: string): string[] => {
        const parent = updatedCells.find(
          (c) => c.type === "table" && (c as TableCellData).stateId === parentStateId
        );
        return parent?.type === "table" ? (parent as TableCellData).lineage : [];
      };

      // Cascade through downstream cells
      outer: for (let i = fromIndex + 1; i < cells.length; i++) {
        const cell = cells[i];

        if (cell.type === "table" && cell.opId && cell.sourceStateId) {
          const parentNewStateId = oldToNew[cell.sourceStateId];
          if (!parentNewStateId) {
            updatedCells.push(cell);
            continue;
          }
          try {
            const { data: result } = await http.post<ExecuteResponse>("/branch", {
              state_id: parentNewStateId,
              op_id: cell.opId,
              params: cell.opParams ?? {},
            });
            if (result.kind !== "data" || !result.state_id) { break outer; }
            oldToNew[cell.stateId] = result.state_id;
            const ownDesc = result.description ?? cell.description;
            updatedCells.push({
              ...cell,
              stateId: result.state_id,
              description: ownDesc,
              rowCount: result.count ?? cell.rowCount,
              sourceStateId: parentNewStateId,
              lineage: [...getParentLineage(parentNewStateId), ownDesc],
            } as TableCellData);
          } catch { break outer; }
        } else if (cell.type === "table" && cell.filterOps && cell.sourceStateId) {
          const parentNewStateId = oldToNew[cell.sourceStateId];
          if (!parentNewStateId) { updatedCells.push(cell); continue; }
          let currentId = parentNewStateId;
          let lastCount = cell.rowCount;
          let lastDesc = cell.description;
          try {
            for (const op of cell.filterOps) {
              const { data } = await http.post<ExecuteResponse>("/branch", {
                state_id: currentId, op_id: op.op_id, params: op.params,
              });
              if (!data.state_id) break;
              currentId = data.state_id;
              if (data.count !== undefined) lastCount = data.count;
              if (data.description) lastDesc = data.description;
            }
          } catch { break outer; }
          oldToNew[cell.stateId] = currentId;
          updatedCells.push({
            ...cell,
            stateId: currentId,
            sourceStateId: parentNewStateId,
            rowCount: lastCount,
            description: lastDesc,
            lineage: [...getParentLineage(parentNewStateId), lastDesc],
          } as TableCellData);
        } else if (cell.type === "chart" && cell.vizParams) {
          const newSourceStateId = oldToNew[cell.sourceStateId];
          if (!newSourceStateId) {
            updatedCells.push(cell);
            continue;
          }
          try {
            const { data: result } = await http.post<ExecuteResponse>("/execute", {
              op_id: cell.opId,
              params: cell.vizParams,
              from_state_id: newSourceStateId,
            });
            if (result.kind !== "viz" || !result.spec) {
              updatedCells.push(cell);
              continue;
            }
            updatedCells.push({
              ...cell,
              spec: result.spec,
              sourceStateId: newSourceStateId,
            } as ChartCellData);
          } catch { break outer; }
        } else {
          updatedCells.push(cell);
        }
      }

      // Warn the user if downstream cells were truncated due to incompatibility
      const expectedCount = cells.length - fromIndex;
      if (updatedCells.length < expectedCount) {
        const n = expectedCount - updatedCells.length;
        useUIStore.getState().setToast({
          text: `${n} cell${n > 1 ? "e eliminate" : "a eliminata"} — incompatibili con il nuovo stato.`,
          kind: "warn",
        });
      }

      replaceCellsFrom(fromIndex, updatedCells);
    },
  });
}
