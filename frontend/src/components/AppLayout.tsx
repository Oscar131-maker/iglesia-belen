import type { ReactNode } from "react";
import { Outlet, NavLink } from "react-router-dom";
import { PermissionGate } from "./PermissionGate";
import { useAuth } from "@/features/auth/useAuth";
import { cn } from "@/lib/utils";

function NavItem({ to, label }: { to: string; label: string }) {
  return (
    <NavLink
      to={to}
      end={to === "/"}
      className={({ isActive }) =>
        cn(
          "block rounded px-2 py-1.5",
          isActive ? "bg-slate-800 font-medium text-white" : "hover:bg-slate-100"
        )
      }
    >
      {label}
    </NavLink>
  );
}

function NavSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mt-4">
      <p className="mb-1 px-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
        {title}
      </p>
      {children}
    </div>
  );
}

export function AppLayout() {
  const { logout } = useAuth();

  return (
    <div className="flex min-h-screen">
      <aside className="w-56 shrink-0 border-r border-slate-200 bg-white p-4">
        <h2 className="mb-4 text-sm font-semibold text-slate-500">Iglesia Belén</h2>
        <nav className="space-y-1 text-sm">
          <NavItem to="/" label="Inicio" />
          <NavSection title="Operación">
            <PermissionGate perm="personas.ver">
              <NavItem to="/personas" label="Personas" />
            </PermissionGate>
            <PermissionGate perm="asistencia.ver">
              <NavItem to="/asistencia" label="Asistencia" />
            </PermissionGate>
            <PermissionGate perm="escuela_dominical.ver">
              <NavItem to="/escuela-dominical" label="Escuela Dominical" />
            </PermissionGate>
            <PermissionGate perm="comprobantes.ver">
              <NavItem to="/comprobantes" label="Comprobantes" />
            </PermissionGate>
            <PermissionGate perm="voz_voto.ver">
              <NavItem to="/voz-voto" label="Voz y Voto" />
            </PermissionGate>
            <PermissionGate perm="cargos.ver">
              <NavItem to="/cargos" label="Cargos" />
            </PermissionGate>
            <PermissionGate perm="registros.ver">
              <NavItem to="/registros" label="Registros" />
            </PermissionGate>
          </NavSection>
          <NavSection title="Administración">
            <PermissionGate perm="campos.ver">
              <NavItem to="/campos" label="Campos" />
            </PermissionGate>
            <PermissionGate perm="catalogos.ver">
              <NavItem to="/catalogos" label="Catálogos" />
            </PermissionGate>
            <PermissionGate perm="parametros.ver">
              <NavItem to="/parametros" label="Parámetros" />
            </PermissionGate>
            <PermissionGate perm="iam.administrar">
              <NavItem to="/usuarios" label="Usuarios" />
            </PermissionGate>
            <PermissionGate perm="documentos.exportar">
              <NavItem to="/reportes" label="Reportes" />
            </PermissionGate>
          </NavSection>
        </nav>
        <button
          onClick={() => logout()}
          className="mt-6 w-full rounded border border-slate-300 px-2 py-1.5 text-sm hover:bg-slate-100"
        >
          Cerrar sesión
        </button>
      </aside>
      <main className="flex-1 bg-slate-50 p-6">
        <Outlet />
      </main>
    </div>
  );
}
