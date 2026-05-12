import { useQuery } from "@tanstack/react-query";
import { http } from "@/api";
import { HistoryResponse } from "@/types/history";
import { K } from "@/constants/keys";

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
