import { createContext, useContext, type ReactNode } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api, send, web, type Session } from "./client";
const context = createContext<{
  session: Session | undefined;
  loading: boolean;
  error: Error | null;
  refresh: () => Promise<void>;
  login: (data: unknown, verify?: boolean) => Promise<Session>;
  logout: () => Promise<void>;
} | null>(null);
export function AuthProvider({ children }: { children: ReactNode }) {
  const client = useQueryClient();
  const query = useQuery({
    queryKey: ["session"],
    queryFn: async () => {
      const session = await api<Session>(web("session/"));
      if (session.user || !session.can_refresh) return session;
      try {
        return await api<Session>(web("refresh/"), { method: "POST" });
      } catch {
        return session;
      }
    },
    retry: false,
    staleTime: 60000,
  });
  async function refresh() {
    await client.invalidateQueries({ queryKey: ["session"] });
  }
  async function login(data: unknown, verify = false) {
    const result = (await send(
      web(verify ? "verify/" : "login/"),
      data,
    )) as Session;
    client.removeQueries({ predicate: (q) => q.queryKey[0] !== "session" });
    if (result.user) client.setQueryData(["session"], result);
    return result;
  }
  async function logout() {
    await send(web("logout/"), {});
    client.clear();
    await refresh();
  }
  return (
    <context.Provider
      value={{
        session: query.data,
        loading: query.isLoading,
        error: query.error,
        refresh,
        login,
        logout,
      }}
    >
      {children}
    </context.Provider>
  );
}
export function useAuth() {
  const value = useContext(context);
  if (!value) throw new Error("AuthProvider required");
  return value;
}
