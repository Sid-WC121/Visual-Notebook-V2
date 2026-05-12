import { useQuery } from "@tanstack/react-query";
import { http } from "@/api";
import { SchemaResponse } from "@/types/schema";
import { K } from "@/constants/keys";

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
    placeholderData: (prev) => prev,
  });
}
