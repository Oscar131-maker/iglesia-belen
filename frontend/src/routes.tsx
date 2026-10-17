import { createBrowserRouter } from "react-router-dom";
import { AuthProvider } from "@/features/auth/useAuth";
import { RequireAuth } from "@/features/auth/RequireAuth";
import { LoginPage } from "@/features/auth/LoginPage";
import { AppLayout } from "@/components/AppLayout";
import { HomePage } from "@/features/home/HomePage";
import { PersonasPage } from "@/features/personas/PersonasPage";
import { PersonaDetallePage } from "@/features/personas/PersonaDetallePage";
import { AsistenciaPage } from "@/features/asistencia/AsistenciaPage";
import { EscuelaDominicalPage } from "@/features/escuela_dominical/EscuelaDominicalPage";
import { ComprobantesPage } from "@/features/comprobantes/ComprobantesPage";
import { VozVotoPage } from "@/features/voz_voto/VozVotoPage";
import { CargosPage } from "@/features/cargos/CargosPage";
import { CamposPage } from "@/features/campos/CamposPage";
import { CatalogosPage } from "@/features/catalogos/CatalogosPage";
import { ParametrosPage } from "@/features/parametros/ParametrosPage";
import { RegistrosPage } from "@/features/registros/RegistrosPage";
import { UsuariosPage } from "@/features/usuarios/UsuariosPage";
import { ReportesPage } from "@/features/reportes/ReportesPage";
import type { ReactNode } from "react";

function WithAuth({ children }: { children: ReactNode }) {
  return <AuthProvider>{children}</AuthProvider>;
}

export const router = createBrowserRouter([
  {
    path: "/login",
    element: (
      <WithAuth>
        <LoginPage />
      </WithAuth>
    ),
  },
  {
    path: "/",
    element: (
      <WithAuth>
        <RequireAuth>
          <AppLayout />
        </RequireAuth>
      </WithAuth>
    ),
    children: [
      { index: true, element: <HomePage /> },
      { path: "personas", element: <PersonasPage /> },
      { path: "personas/:personaId", element: <PersonaDetallePage /> },
      { path: "asistencia", element: <AsistenciaPage /> },
      { path: "escuela-dominical", element: <EscuelaDominicalPage /> },
      { path: "comprobantes", element: <ComprobantesPage /> },
      { path: "voz-voto", element: <VozVotoPage /> },
      { path: "cargos", element: <CargosPage /> },
      { path: "campos", element: <CamposPage /> },
      { path: "catalogos", element: <CatalogosPage /> },
      { path: "parametros", element: <ParametrosPage /> },
      { path: "usuarios", element: <UsuariosPage /> },
      { path: "registros", element: <RegistrosPage /> },
      { path: "reportes", element: <ReportesPage /> },
    ],
  },
]);
