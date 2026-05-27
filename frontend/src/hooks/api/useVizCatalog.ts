import { useQuery } from "@tanstack/react-query";
import { fetchVizCatalog } from "@/services/api";
import { K } from "@/constants/keys";

export function useVizCatalog() {
  return useQuery({
    queryKey: K.vizCatalog,
    queryFn: fetchVizCatalog,
    staleTime: Infinity,
  });
}
