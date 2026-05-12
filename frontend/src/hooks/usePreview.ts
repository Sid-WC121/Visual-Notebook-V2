import { useQuery } from "@tanstack/react-query";
import { http } from "@/api/client";
import { PreviewResponse } from "@/types/data.types";
import { K } from "@/hooks/keys";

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
