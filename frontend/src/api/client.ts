import axios from "axios";

import type { ExecuteResponse } from "./types";

// `withCredentials: true` lets the session cookie ride along on every
// request. The backend sets it on first response; the browser stores
// and replays it. Vite proxies `/api/*` so no CORS host issues.
export const http = axios.create({
  baseURL: "/api",
  withCredentials: true,
  timeout: 30_000,
});

http.interceptors.response.use(
  (r) => r,
  (err) => {
    // Funnel API errors into a single "detail" string when present.
    const detail = err?.response?.data?.detail;
    if (typeof detail === "string") {
      err.message = detail;
    }
    return Promise.reject(err);
  },
);

// ── Imperative helpers ────────────────────────────────────────────────
// Used by the notebook store to chain calls during a cascade rebase.
// React-Query hooks wrap these for components, but in store actions we
// already orchestrate everything ourselves — calling axios directly is
// simpler than going through useMutation.

export async function branchOp(
  stateId: string,
  opId: string,
  params: Record<string, unknown>,
): Promise<ExecuteResponse> {
  const { data } = await http.post<ExecuteResponse>("/branch", {
    state_id: stateId,
    op_id: opId,
    params,
  });
  return data;
}

export async function executeFromState(
  opId: string,
  params: Record<string, unknown>,
  fromStateId: string,
): Promise<ExecuteResponse> {
  const { data } = await http.post<ExecuteResponse>("/execute", {
    op_id: opId,
    params,
    from_state_id: fromStateId,
  });
  return data;
}
