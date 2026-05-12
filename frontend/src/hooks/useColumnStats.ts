import { useQuery } from "@tanstack/react-query";
import { http } from "@/api";
import { ColumnStats } from "@/types/data";
import { K } from "@/constants/keys";

export function useColumnStats(column: string | null, stateId?: string, enabled = true) {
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
