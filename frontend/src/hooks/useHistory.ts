import { useQuery } from "@tanstack/react-query";
import { http } from "@/api/client";
import { HistoryResponse } from "@/types/history.types";
import { K } from "@/hooks/keys";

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
