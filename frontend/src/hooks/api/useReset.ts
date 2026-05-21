import { useMutation, useQueryClient } from "@tanstack/react-query";
import { resetSession } from "@/services/api";
import { useNotebookStore } from "@/store/notebook";
import { K } from "@/constants/keys";
import type { SessionInfo } from "@/types/session";

export function useReset() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: resetSession,
    onSuccess: async () => {
      useNotebookStore.getState().restoreNotebook([]);
      qc.setQueryData<SessionInfo | undefined>(K.session, (current) =>
        current
          ? { ...current, has_data: false, dataset_name: null, last_error: null }
          : current,
      );
      await qc.cancelQueries();
      qc.removeQueries({ queryKey: ["preview"] });
      qc.removeQueries({ queryKey: ["schema"] });
      qc.removeQueries({ queryKey: ["column-stats"] });
      qc.removeQueries({ queryKey: K.history });
      qc.invalidateQueries({ queryKey: K.session });
      qc.invalidateQueries({ queryKey: K.secondaryList });
    },
  });
}
