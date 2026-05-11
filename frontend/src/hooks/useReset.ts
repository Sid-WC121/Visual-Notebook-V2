import { useMutation, useQueryClient } from "@tanstack/react-query";
import { http } from "@/api/client";

export function useReset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async () => {
      await http.post("/reset");
    },
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
}
