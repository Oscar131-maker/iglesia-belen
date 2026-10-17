import type { ReactNode } from "react";
import { useAuth } from "@/features/auth/useAuth";

interface PermissionGateProps {
  perm: string;
  children: ReactNode;
  fallback?: ReactNode;
}

/**
 * Oculta/muestra acciones de UI segun el permiso del usuario actual.
 * La seguridad real SIEMPRE se valida en la API (require_permission).
 */
export function PermissionGate({ perm, children, fallback = null }: PermissionGateProps) {
  const { hasPermission } = useAuth();
  if (!hasPermission(perm)) return <>{fallback}</>;
  return <>{children}</>;
}
