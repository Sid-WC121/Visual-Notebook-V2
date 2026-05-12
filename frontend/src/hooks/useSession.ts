import { useQuery } from "@tanstack/react-query";
import { http } from "@/api";
import { SessionInfo } from "@/types/session";
import { K } from "@/constants/keys";

export function useSession() {
  return useQuery({
    queryKey: K.session,
    queryFn: async (): Promise<SessionInfo> => {
      const { data } = await http.get<SessionInfo>("/session");
      return data;
    },
  });
}
