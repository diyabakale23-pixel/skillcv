import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { api, setUnauthorizedHandler, type User } from "@/lib/api";

type Status = "loading" | "authenticated" | "anonymous";
interface AuthState {
  user: User | null;
  status: Status;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  deleteAccount: (password: string) => Promise<void>;
  setUser: (user: User) => void;
}
const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUserState] = useState<User | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  const signedOut = useCallback(() => { setUserState(null); setStatus("anonymous"); }, []);
  const signedIn = useCallback((next: User) => { setUserState(next); setStatus("authenticated"); }, []);

  useEffect(() => {
    setUnauthorizedHandler(signedOut);
    let cancelled = false;
    api.me().then(next => { if (!cancelled) signedIn(next); }).catch(() => { if (!cancelled) signedOut(); });
    return () => { cancelled = true; setUnauthorizedHandler(null); };
  }, [signedIn, signedOut]);

  const value = useMemo<AuthState>(() => ({
    user, status,
    login: async (email, password) => signedIn(await api.login(email, password)),
    register: async (name, email, password) => signedIn(await api.register(name, email, password)),
    logout: async () => { try { await api.logout(); } finally { signedOut(); } },
    deleteAccount: async password => { await api.deleteAccount(password); signedOut(); },
    setUser: signedIn,
  }), [user, status, signedIn, signedOut]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("AuthProvider is required");
  return context;
}
