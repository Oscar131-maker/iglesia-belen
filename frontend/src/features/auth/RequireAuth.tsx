import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "./useAuth";

export function RequireAuth({ children }: { children: ReactNode }) {
  const { userId } = useAuth();
  if (!userId) return <Navigate to="/login" replace />;
  return <>{children}</>;
}
