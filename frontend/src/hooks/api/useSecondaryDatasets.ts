import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  checkJoinCompatibility,
  deleteSecondaryDataset,
  fetchSecondaryDatasets,
  fetchSecondaryPreview,
  uploadSecondaryDataset,
} from "@/services/api";
import { K } from "@/constants/keys";
import type { JoinCompatRequest } from "@/types/joins";

export function useSecondaryDatasets(enabled = true) {
  return useQuery({
    queryKey: K.secondaryList,
    queryFn: fetchSecondaryDatasets,
    enabled,
    staleTime: 30_000,
  });
}

export function useSecondaryPreview(name: string | null) {
  return useQuery({
    queryKey: K.secondaryPreview(name ?? ""),
    queryFn: () => fetchSecondaryPreview(name as string),
    enabled: !!name,
    staleTime: 60_000,
  });
}

export function useUploadSecondary() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: uploadSecondaryDataset,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: K.secondaryList });
    },
  });
}

export function useDeleteSecondary() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: deleteSecondaryDataset,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: K.secondaryList });
    },
  });
}

export function useJoinCompatibility(req: JoinCompatRequest | null) {
  return useQuery({
    queryKey: req
      ? K.joinCompat(
          req.secondary_dataset,
          req.left_on,
          req.right_on,
          req.primary_state_id ?? undefined,
        )
      : ["join-compat", "disabled"],
    queryFn: () => checkJoinCompatibility(req as JoinCompatRequest),
    enabled: !!req && !!req.secondary_dataset && !!req.left_on && !!req.right_on,
    staleTime: 30_000,
    retry: false,
  });
}
