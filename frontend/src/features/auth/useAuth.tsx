import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { axiosInstance, setAccessToken } from "@/api/axios-instance";

interface JwtPayload {
  sub: string;
  permisos: string[];
  campo_id: string | null;
  exp: number;
}

function decodeJwt(token: string): JwtPayload {
  const payload = token.split(".")[1];
  return JSON.parse(atob(payload.replace(/-/g, "+").replace(/_/g, "/")));
}

interface AuthState {
  userId: string | null;
  permisos: string[];
  campoId: string | null;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ userId: null, permisos: [], campoId: null });

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await axiosInstance.post("/auth/login", { email, password });
    setAccessToken(data.access_token);
    const payload = decodeJwt(data.access_token);
    setState({ userId: payload.sub, permisos: payload.permisos ?? [], campoId: payload.campo_id });
  }, []);

  const logout = useCallback(async () => {
    await axiosInstance.post("/auth/logout");
    setAccessToken(null);
    setState({ userId: null, permisos: [], campoId: null });
  }, []);

  const hasPermission = useCallback(
    (perm: string) => state.permisos.includes("*") || state.permisos.includes(perm),
    [state.permisos]
  );

  const value = useMemo(
    () => ({ ...state, login, logout, hasPermission }),
    [state, login, logout, hasPermission]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de <AuthProvider>");
  return ctx;
}
