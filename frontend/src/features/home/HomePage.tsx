import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { axiosInstance } from "@/api/axios-instance";
import { Card, PageHeader } from "@/components/ui";
import { useAuth } from "@/features/auth/useAuth";

interface Dashboard {
  miembros_activos: number;
  miembros_inactivos: number;
  visitantes: number;
  nuevos_miembros_mes: number;
  nuevos_visitantes_mes: number;
  promedio_asistencia_mensual: number;
  asistencia_por_mes: { mes: string; total: number }[];
  asistencia_por_culto: { culto: string; total: number }[];
  crecimiento_membresia: { mes: string; nuevos: number }[];
  visitantes_por_mes: { mes: string; total: number }[];
}

const MODULOS = [
  { to: "/personas", perm: "personas.ver", titulo: "Personas", desc: "Miembros y visitas, fusión de duplicados." },
  { to: "/asistencia", perm: "asistencia.ver", titulo: "Asistencia", desc: "Registro de asistencia a cultos y comprobantes." },
  { to: "/escuela-dominical", perm: "escuela_dominical.ver", titulo: "Escuela Dominical", desc: "Registro por clase y tiempo, reporte mensual." },
  { to: "/comprobantes", perm: "comprobantes.ver", titulo: "Comprobantes", desc: "Emisión de comprobantes financieros." },
  { to: "/voz-voto", perm: "voz_voto.ver", titulo: "Voz y Voto", desc: "Sesiones de asamblea y elegibilidad." },
  { to: "/cargos", perm: "cargos.ver", titulo: "Cargos", desc: "Asignación de cargos a personas." },
  { to: "/registros", perm: "registros.ver", titulo: "Registros varios", desc: "Bautismos, matrimonios, presentaciones y más." },
  { to: "/campos", perm: "campos.ver", titulo: "Campos", desc: "Campos eclesiásticos." },
  { to: "/catalogos", perm: "catalogos.ver", titulo: "Catálogos", desc: "Valores de catálogos administrables." },
  { to: "/parametros", perm: "parametros.ver", titulo: "Parámetros", desc: "Configuración del sistema." },
  { to: "/usuarios", perm: "iam.administrar", titulo: "Usuarios", desc: "Usuarios, roles y permisos." },
  { to: "/reportes", perm: "documentos.exportar", titulo: "Reportes", desc: "Exportaciones en XLSX y PDF." },
];

const COLORES_ESTADO = ["#16a34a", "#d97706"];

function StatCard({ titulo, valor }: { titulo: string; valor: number | string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-xs font-semibold uppercase text-slate-500">{titulo}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-800">{valor}</p>
    </div>
  );
}

export function HomePage() {
  const { hasPermission } = useAuth();
  const modulos = MODULOS.filter((m) => hasPermission(m.perm));

  const { data: dash } = useQuery({
    queryKey: ["reportes", "dashboard"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Dashboard>("/reportes/dashboard");
      return data;
    },
    enabled: hasPermission("reportes.ver"),
  });

  // Fusiona las series de visitantes y miembros nuevos por mes.
  const crecimiento = (() => {
    if (!dash) return [];
    const porMes = new Map<string, { mes: string; visitantes: number; nuevos: number }>();
    for (const v of dash.visitantes_por_mes) {
      porMes.set(v.mes, { mes: v.mes, visitantes: v.total, nuevos: 0 });
    }
    for (const c of dash.crecimiento_membresia) {
      const fila = porMes.get(c.mes) ?? { mes: c.mes, visitantes: 0, nuevos: 0 };
      fila.nuevos = c.nuevos;
      porMes.set(c.mes, fila);
    }
    return [...porMes.values()].sort((a, b) => a.mes.localeCompare(b.mes));
  })();

  return (
    <div className="space-y-4">
      <PageHeader title="Panel principal" />

      {dash && (
        <>
          <div className="grid max-w-4xl grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            <StatCard titulo="Miembros activos" valor={dash.miembros_activos} />
            <StatCard titulo="Miembros inactivos" valor={dash.miembros_inactivos} />
            <StatCard titulo="Visitantes" valor={dash.visitantes} />
            <StatCard titulo="Prom. asistencia/mes" valor={dash.promedio_asistencia_mensual} />
            <StatCard titulo="Nuevos miembros (mes)" valor={dash.nuevos_miembros_mes} />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card title="Asistencia mensual (12 meses)">
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={dash.asistencia_por_mes}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="mes" fontSize={11} />
                  <YAxis fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="total" fill="#334155" name="Asistencias" />
                </BarChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Asistencia por culto">
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={dash.asistencia_por_culto} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" fontSize={11} />
                  <YAxis type="category" dataKey="culto" width={140} fontSize={11} />
                  <Tooltip />
                  <Bar dataKey="total" fill="#1d4ed8" name="Asistencias" />
                </BarChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Miembros activos / inactivos">
              <ResponsiveContainer width="100%" height={220}>
                <PieChart>
                  <Pie
                    data={[
                      { name: "Activos", value: dash.miembros_activos },
                      { name: "Inactivos", value: dash.miembros_inactivos },
                    ]}
                    dataKey="value"
                    nameKey="name"
                    outerRadius={80}
                    label
                  >
                    {[0, 1].map((i) => (
                      <Cell key={i} fill={COLORES_ESTADO[i]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </Card>

            <Card title="Crecimiento de membresía y visitantes">
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={crecimiento}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="mes" fontSize={11} />
                  <YAxis fontSize={11} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="visitantes" fill="#d97706" name="Visitantes" />
                  <Bar dataKey="nuevos" fill="#16a34a" name="Nuevos miembros" />
                </BarChart>
              </ResponsiveContainer>
            </Card>
          </div>
        </>
      )}

      <div>
        <h2 className="mb-2 text-sm font-semibold text-slate-700">Módulos</h2>
        <div className="grid max-w-3xl grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {modulos.map((m) => (
            <Link
              key={m.to}
              to={m.to}
              className="rounded-lg border border-slate-200 bg-white p-4 hover:border-slate-400"
            >
              <h3 className="text-sm font-semibold text-slate-800">{m.titulo}</h3>
              <p className="mt-1 text-xs text-slate-500">{m.desc}</p>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
