import { useQuery } from "@tanstack/react-query";
import { http } from "@/api/client";
import { SessionInfo } from "@/types/session.types";
import { K } from "@/hooks/keys";

export function useSession() {
  return useQuery({
    queryKey: K.session,
    queryFn: async (): Promise<SessionInfo> => {
      const { data } = await http.get<SessionInfo>("/session");
      return data;
    },
  });
}
