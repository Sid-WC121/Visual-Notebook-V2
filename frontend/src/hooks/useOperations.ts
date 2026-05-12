import { useQuery } from "@tanstack/react-query";
import { http } from "@/api/client";
import { OperationsCatalog } from "@/types/operations.types";
import { K } from "@/hooks/keys";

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
