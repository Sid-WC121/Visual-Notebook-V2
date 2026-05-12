import axios from "axios";
import type { ExecuteResponse } from "@/types/execution.types";

export const http = axios.create({
  baseURL: "/api",
  withCredentials: true,
  timeout: 30_000,
});

http.interceptors.response.use(
  (r) => r,
  (err) => {
    const detail = err?.response?.data?.detail;
    if (typeof detail === "string") {
      err.message = detail;
    }
    return Promise.reject(err);
  },
);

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
