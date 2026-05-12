import { useMutation, useQueryClient } from "@tanstack/react-query";
import { http } from "@/api/client";
import { UploadResponse } from "@/types/session.types";
import { K } from "@/hooks/keys";

export function useUpload() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (file: File): Promise<UploadResponse> => {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await http.post<UploadResponse>("/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      return data;
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: K.session });
      qc.invalidateQueries({ queryKey: K.history });
    },
  });
}
