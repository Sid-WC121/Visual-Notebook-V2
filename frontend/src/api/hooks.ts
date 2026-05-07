import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { http } from "./client";
import type {
  ColumnStats,
  ExecuteResponse,
  HistoryResponse,
  OperationsCatalog,
  PreviewResponse,
  SchemaResponse,
  SessionInfo,
  UploadResponse,
} from "./types";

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
