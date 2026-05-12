import { useMutation } from "@tanstack/react-query";
import { http } from "@/api/client";
import { ExecuteResponse } from "@/types/execution.types";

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
