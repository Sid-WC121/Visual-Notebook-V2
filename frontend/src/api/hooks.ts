/**
 * TanStack Query hooks — one per endpoint. Components import from here
 * and don't touch axios directly.
 *
 * `enabled: hasData` gates schema/preview/history hooks on the upload
 * step. `invalidateQueries` is centralised in `useExecute` so any data
 * mutation refreshes the dependent caches.
 */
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
  schema: ["schema"] as const,
  preview: (n: number, offset: number) => ["preview", n, offset] as const,
  ops: ["operations"] as const,
  history: ["history"] as const,
  colStats: (col: string) => ["column-stats", col] as const,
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
    staleTime: Infinity, // operations catalog is static at runtime
  });
}

export function useSchema(enabled: boolean) {
  return useQuery({
    queryKey: K.schema,
    enabled,
    queryFn: async (): Promise<SchemaResponse> => {
      const { data } = await http.get<SchemaResponse>("/schema");
      return data;
    },
  });
}

export function usePreview(enabled: boolean, n = 50, offset = 0) {
  return useQuery({
    queryKey: K.preview(n, offset),
    enabled,
    queryFn: async (): Promise<PreviewResponse> => {
      const { data } = await http.get<PreviewResponse>("/preview", {
        params: { n, offset },
      });
      return data;
    },
    // Keep the previous page visible while the next one loads —
    // smoother pagination, no flicker between rows.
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

export function useColumnStats(column: string | null, enabled: boolean) {
  return useQuery({
    queryKey: K.colStats(column ?? ""),
    enabled: !!column && enabled,
    queryFn: async (): Promise<ColumnStats> => {
      const { data } = await http.get<ColumnStats>("/column-stats", {
        params: { column },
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
      qc.invalidateQueries({ queryKey: K.schema });
      qc.invalidateQueries({ queryKey: ["preview"] });
      qc.invalidateQueries({ queryKey: K.history });
    },
  });
}

export function useExecute() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (req: { op_id: string; params: Record<string, unknown> }) => {
      const { data } = await http.post<ExecuteResponse>("/execute", req);
      return data;
    },
    onSuccess: (result) => {
      // Data ops change schema/preview/history; viz/view leave them alone.
      if (result.kind === "data") {
        qc.invalidateQueries({ queryKey: K.schema });
        qc.invalidateQueries({ queryKey: ["preview"] });
        qc.invalidateQueries({ queryKey: K.history });
      }
    },
  });
}

export function useGoto() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (state_id: string) => {
      const { data } = await http.post("/goto", { state_id });
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: K.schema });
      qc.invalidateQueries({ queryKey: ["preview"] });
      qc.invalidateQueries({ queryKey: K.history });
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
