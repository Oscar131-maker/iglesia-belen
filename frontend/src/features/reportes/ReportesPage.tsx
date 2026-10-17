import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { ExportButton } from "@/components/ExportButton";
import {
  Badge,
  Button,
  Card,
  EmptyRow,
  Field,
  Input,
  PageHeader,
  Select,
  SimpleTable,
} from "@/components/ui";
import { useAuth } from "@/features/auth/useAuth";
import { descargarArchivo, fmtFecha } from "@/lib/download";

const REPORTES_ASYNC = [
  { reporte: "membresia", titulo: "Membresía", desc: "Estado de membresía de las personas." },
  { reporte: "asistencia", titulo: "Asistencia", desc: "Consolidado de asistencia a cultos." },
  { reporte: "escuela_dominical", titulo: "Escuela Dominical", desc: "Consolidado de registros de ED." },
  { reporte: "personas", titulo: "Personas", desc: "Padrón de personas." },
  { reporte: "voz_voto", titulo: "Voz y Voto", desc: "Sesiones y elegibilidad." },
];

const MESES = [
  "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
  "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
];

interface MatrizMes {
  anio: number;
  mes: number;
  columnas: { tipo_nombre: string; clasificacion: string; cuenta_para_membresia: boolean }[];
  filas: {
    persona_id: string;
    hermano: string;
    por_culto: Record<string, number>;
    dias_justificados: number;
    total_asistencia: number;
    porcentaje_cumplimiento: number;
  }[];
}

interface MatrizAnual {
  anio: number;
  meses: { mes: number; total: number }[];
  filas: {
    persona_id: string;
    hermano: string;
    por_mes: Record<string, number>;
    cenas: number;
    sesiones: number;
    especiales: number;
  }[];
}

interface Liderazgo {
  filas: {
    persona_id: string;
    hermano: string;
    cargos: string;
    areas: string;
    asistidas: number;
    justificados: number;
    total_cultos: number;
    porcentaje: number;
  }[];
}

interface Alertas {
  semanas: number;
  total: number;
  personas: {
    persona_id: string;
    hermano: string;
    telefono: string | null;
    ultima_asistencia: string | null;
    dias_sin_asistir: number | null;
  }[];
}

interface ResumenMembresia {
  total: number;
  activos: number;
  inactivos: number;
  en_proceso: number;
  bajas: number;
  varones: number;
  mujeres: number;
  nuevos_este_anio: number;
  por_barrio: { barrio: string; total: number }[];
  por_anio_ingreso: { anio: number; total: number }[];
  por_sociedad: { sociedad: string; total: number }[];
  por_edad: { rango: string; total: number }[];
}

interface VisitantesReporte {
  filas: {
    persona_id: string;
    nombre: string;
    es_miembro: boolean;
    asistencias: number;
    recurrente: boolean;
  }[];
  totales: { visitantes: number; recurrentes: number; convertidos: number };
}

function DescargaDirecta({ path, nombre, label }: { path: string; nombre: string; label: string }) {
  const [loading, setLoading] = useState(false);
  return (
    <Button
      variant="secondary"
      disabled={loading}
      onClick={async () => {
        setLoading(true);
        try {
          await descargarArchivo(path, {}, nombre);
        } finally {
          setLoading(false);
        }
      }}
    >
      {loading ? "Generando..." : label}
    </Button>
  );
}

function MatrizMesCard() {
  const hoyD = new Date();
  const [anio, setAnio] = useState(hoyD.getFullYear());
  const [mes, setMes] = useState(hoyD.getMonth() + 1);

  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "matriz-mes", anio, mes],
    queryFn: async () => {
      const { data } = await axiosInstance.get<MatrizMes>("/reportes/asistencia-membresia", {
        params: { anio, mes },
      });
      return data;
    },
  });

  return (
    <Card title="Asistencia de membresía por mes y culto">
      <div className="mb-3 flex items-center gap-3">
        <Field label="Año">
          <Select value={String(anio)} onChange={(e) => setAnio(Number(e.target.value))} className="w-24">
            {Array.from({ length: 5 }, (_, i) => hoyD.getFullYear() - 2 + i).map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </Select>
        </Field>
        <Field label="Mes">
          <Select value={String(mes)} onChange={(e) => setMes(Number(e.target.value))} className="w-36">
            {MESES.map((m, i) => (
              <option key={m} value={i + 1}>{m}</option>
            ))}
          </Select>
        </Field>
      </div>

      {!data || isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : data.columnas.length === 0 ? (
        <p className="text-sm text-slate-500">No hay cultos registrados en ese mes.</p>
      ) : (
        <SimpleTable
          headers={[
            "Nº", "Hermano",
            ...data.columnas.map((c) => c.tipo_nombre),
            "Días justific.", "Total", "% Cumpl.",
          ]}
        >
          {data.filas.length === 0 ? (
            <EmptyRow colSpan={data.columnas.length + 4} />
          ) : (
            data.filas.map((f, i) => (
              <tr key={f.persona_id} className={f.porcentaje_cumplimiento < 50 ? "bg-red-50" : ""}>
                <td className="px-3 py-2 text-slate-400">{i + 1}</td>
                <td className="px-3 py-2">{f.hermano}</td>
                {data.columnas.map((c) => (
                  <td key={c.tipo_nombre} className="px-3 py-2 text-center">
                    {f.por_culto[c.tipo_nombre] ?? ""}
                  </td>
                ))}
                <td className="px-3 py-2 text-center">{f.dias_justificados}</td>
                <td className="px-3 py-2 text-center font-medium">{f.total_asistencia}</td>
                <td className="px-3 py-2 text-center">
                  <Badge color={f.porcentaje_cumplimiento >= 50 ? "green" : "red"}>
                    {f.porcentaje_cumplimiento}%
                  </Badge>
                </td>
              </tr>
            ))
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

function MatrizAnualCard() {
  const [anio, setAnio] = useState(new Date().getFullYear());

  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "matriz-anual", anio],
    queryFn: async () => {
      const { data } = await axiosInstance.get<MatrizAnual>("/reportes/asistencia-membresia-anual", {
        params: { anio },
      });
      return data;
    },
  });

  const meses = data?.meses.map((m) => m.mes) ?? [];

  return (
    <Card title="Asistencia de membresía por año (hermano × mes)">
      <div className="mb-3">
        <Field label="Año">
          <Select value={String(anio)} onChange={(e) => setAnio(Number(e.target.value))} className="w-24">
            {Array.from({ length: 5 }, (_, i) => new Date().getFullYear() - 2 + i).map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </Select>
        </Field>
      </div>

      {!data || isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : (
        <SimpleTable
          headers={[
            "Nº", "Hermano",
            ...meses.map((m) => MESES[m - 1]),
            "Cenas", "Sesiones", "Especiales",
          ]}
        >
          {data.filas.length === 0 ? (
            <EmptyRow colSpan={meses.length + 5} />
          ) : (
            data.filas.map((f, i) => (
              <tr key={f.persona_id}>
                <td className="px-3 py-2 text-slate-400">{i + 1}</td>
                <td className="px-3 py-2">{f.hermano}</td>
                {meses.map((m) => (
                  <td key={m} className="px-3 py-2 text-center">
                    {f.por_mes[String(m)] ?? f.por_mes[m] ?? ""}
                  </td>
                ))}
                <td className="px-3 py-2 text-center">{f.cenas}</td>
                <td className="px-3 py-2 text-center">{f.sesiones}</td>
                <td className="px-3 py-2 text-center">{f.especiales}</td>
              </tr>
            ))
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

function LiderazgoCard() {
  const hoyD = new Date();
  const [anio, setAnio] = useState(hoyD.getFullYear());
  const [mes, setMes] = useState(hoyD.getMonth() + 1);

  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "liderazgo", anio, mes],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Liderazgo>("/reportes/asistencia-liderazgo", {
        params: { anio, mes },
      });
      return data;
    },
  });

  return (
    <Card title="Asistencia del liderazgo por área de servicio">
      <div className="mb-3 flex items-center gap-3">
        <Field label="Año">
          <Select value={String(anio)} onChange={(e) => setAnio(Number(e.target.value))} className="w-24">
            {Array.from({ length: 5 }, (_, i) => hoyD.getFullYear() - 2 + i).map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </Select>
        </Field>
        <Field label="Mes">
          <Select value={String(mes)} onChange={(e) => setMes(Number(e.target.value))} className="w-36">
            {MESES.map((m, i) => (
              <option key={m} value={i + 1}>{m}</option>
            ))}
          </Select>
        </Field>
      </div>

      {!data || isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : (
        <SimpleTable headers={["Nº", "Hermano", "Cargos", "Asistidas", "Justificados", "Total cultos", "% Cumpl."]}>
          {data.filas.length === 0 ? (
            <EmptyRow colSpan={7} />
          ) : (
            data.filas.map((f, i) => (
              <tr key={f.persona_id} className={f.porcentaje < 50 ? "bg-red-50" : ""}>
                <td className="px-3 py-2 text-slate-400">{i + 1}</td>
                <td className="px-3 py-2">{f.hermano}</td>
                <td className="px-3 py-2 text-xs text-slate-600">{f.cargos}</td>
                <td className="px-3 py-2 text-center">{f.asistidas}</td>
                <td className="px-3 py-2 text-center">{f.justificados}</td>
                <td className="px-3 py-2 text-center">{f.total_cultos}</td>
                <td className="px-3 py-2 text-center">
                  <Badge color={f.porcentaje >= 50 ? "green" : "red"}>{f.porcentaje}%</Badge>
                </td>
              </tr>
            ))
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

function AlertasCard() {
  const [semanas, setSemanas] = useState(4);

  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "alertas", semanas],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Alertas>("/reportes/alertas", {
        params: { semanas },
      });
      return data;
    },
  });

  return (
    <Card title="Alertas de ausencia prolongada">
      <div className="mb-3 flex items-center gap-3">
        <Field label="Período">
          <Select value={String(semanas)} onChange={(e) => setSemanas(Number(e.target.value))} className="w-36">
            {[2, 3, 4, 8].map((s) => (
              <option key={s} value={s}>{s} semanas</option>
            ))}
          </Select>
        </Field>
        {data && (
          <p className="text-sm text-slate-600">
            <b>{data.total}</b> miembros sin asistencia en las últimas {semanas} semanas
            <span className="ml-2 text-xs text-slate-400">(herramienta de seguimiento pastoral)</span>
          </p>
        )}
      </div>

      {!data || isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : (
        <SimpleTable headers={["Hermano", "Teléfono", "Última asistencia", "Días sin asistir"]}>
          {data.personas.length === 0 ? (
            <EmptyRow colSpan={4}>Todos asistieron recientemente</EmptyRow>
          ) : (
            data.personas.map((p) => (
              <tr key={p.persona_id}>
                <td className="px-3 py-2">{p.hermano}</td>
                <td className="px-3 py-2">{p.telefono ?? "-"}</td>
                <td className="px-3 py-2">{fmtFecha(p.ultima_asistencia)}</td>
                <td className="px-3 py-2">{p.dias_sin_asistir ?? "-"}</td>
              </tr>
            ))
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

function ResumenMembresiaCard() {
  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "membresia-resumen"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<ResumenMembresia>("/reportes/membresia");
      return data;
    },
  });

  if (!data || isFetching) return <Card title="Membresía"><p className="text-sm text-slate-500">Cargando...</p></Card>;

  return (
    <Card title="Membresía">
      <div className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-4">
        <p>Total: <b>{data.total}</b></p>
        <p>Activos: <b className="text-green-700">{data.activos}</b></p>
        <p>Inactivos: <b className="text-amber-700">{data.inactivos}</b></p>
        <p>Bajas: <b className="text-red-700">{data.bajas}</b></p>
        <p>Varones: <b>{data.varones}</b></p>
        <p>Mujeres: <b>{data.mujeres}</b></p>
        <p>Nuevos este año: <b>{data.nuevos_este_anio}</b></p>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div>
          <p className="mb-1 text-xs font-semibold uppercase text-slate-500">Por sociedad</p>
          <ul className="space-y-0.5 text-sm">
            {data.por_sociedad.map((s) => (
              <li key={s.sociedad}>{s.sociedad}: <b>{s.total}</b></li>
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-1 text-xs font-semibold uppercase text-slate-500">Por barrio</p>
          <ul className="space-y-0.5 text-sm">
            {data.por_barrio.slice(0, 8).map((b) => (
              <li key={b.barrio}>{b.barrio}: <b>{b.total}</b></li>
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-1 text-xs font-semibold uppercase text-slate-500">Por año de ingreso</p>
          <ul className="space-y-0.5 text-sm">
            {data.por_anio_ingreso.map((a) => (
              <li key={a.anio}>{a.anio}: <b>{a.total}</b></li>
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-1 text-xs font-semibold uppercase text-slate-500">Por edad</p>
          <ul className="space-y-0.5 text-sm">
            {data.por_edad.map((e) => (
              <li key={e.rango}>{e.rango}: <b>{e.total}</b></li>
            ))}
          </ul>
        </div>
      </div>
    </Card>
  );
}

function VisitantesCard() {
  const hoyD = new Date();
  const inicioAnio = `${hoyD.getFullYear()}-01-01`;
  const [desde, setDesde] = useState(inicioAnio);
  const [hasta, setHasta] = useState(hoyD.toISOString().slice(0, 10));

  const { data, isFetching } = useQuery({
    queryKey: ["reportes", "visitantes", desde, hasta],
    queryFn: async () => {
      const { data } = await axiosInstance.get<VisitantesReporte>("/reportes/visitantes", {
        params: { desde, hasta },
      });
      return data;
    },
  });

  return (
    <Card title="Visitantes">
      <div className="mb-3 flex items-end gap-3">
        <Field label="Desde">
          <Input type="date" value={desde} onChange={(e) => setDesde(e.target.value)} />
        </Field>
        <Field label="Hasta">
          <Input type="date" value={hasta} onChange={(e) => setHasta(e.target.value)} />
        </Field>
        {data && (
          <p className="text-sm text-slate-600">
            <b>{data.totales.visitantes}</b> nuevos · <b>{data.totales.recurrentes}</b> recurrentes ·{" "}
            <b className="text-green-700">{data.totales.convertidos}</b> convertidos a miembros
          </p>
        )}
      </div>

      {!data || isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : (
        <SimpleTable headers={["Nombre", "Asistencias", "Estado"]}>
          {data.filas.length === 0 ? (
            <EmptyRow colSpan={3}>Sin visitantes en el período</EmptyRow>
          ) : (
            data.filas.map((f) => (
              <tr key={f.persona_id}>
                <td className="px-3 py-2">{f.nombre}</td>
                <td className="px-3 py-2 text-center">{f.asistencias}</td>
                <td className="px-3 py-2">
                  {f.es_miembro ? (
                    <Badge color="green">Convirtió a miembro</Badge>
                  ) : f.recurrente ? (
                    <Badge color="amber">Recurrente</Badge>
                  ) : (
                    <Badge>Visita única</Badge>
                  )}
                </td>
              </tr>
            ))
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

export function ReportesPage() {
  const { hasPermission } = useAuth();
  const [vista, setVista] = useState<"pantalla" | "exportar">("pantalla");

  return (
    <div className="space-y-4">
      <PageHeader title="Reportes">
        <div className="flex gap-1">
          <Button variant="secondary" onClick={() => setVista("pantalla")} className={vista === "pantalla" ? "bg-slate-800 text-white" : ""}>
            En pantalla
          </Button>
          <Button variant="secondary" onClick={() => setVista("exportar")} className={vista === "exportar" ? "bg-slate-800 text-white" : ""}>
            Exportar
          </Button>
        </div>
      </PageHeader>

      {vista === "pantalla" ? (
        <>
          <MatrizMesCard />
          <MatrizAnualCard />
          <LiderazgoCard />
          <AlertasCard />
          <ResumenMembresiaCard />
          <VisitantesCard />
        </>
      ) : (
        <>
          <Card title="Exportaciones directas (XLSX)">
            <div className="flex flex-wrap gap-3">
              {hasPermission("asistencia.ver") && (
                <DescargaDirecta
                  path="/asistencia/registros/exportar"
                  nombre="asistencia.xlsx"
                  label="Asistencia (XLSX)"
                />
              )}
              {hasPermission("escuela_dominical.ver") && (
                <DescargaDirecta
                  path="/escuela-dominical/registros/exportar"
                  nombre="escuela_dominical.xlsx"
                  label="Escuela Dominical (XLSX)"
                />
              )}
            </div>
          </Card>

          <Card title="Exportaciones en segundo plano">
            <p className="mb-3 text-xs text-slate-500">
              Se generan de forma asíncrona; el archivo se descarga automáticamente al completarse.
            </p>
            <div className="space-y-3">
              {REPORTES_ASYNC.map((r) => (
                <div
                  key={r.reporte}
                  className="flex flex-wrap items-center gap-3 border-b border-slate-100 pb-3 last:border-0 last:pb-0"
                >
                  <div className="w-48">
                    <p className="text-sm font-medium text-slate-800">{r.titulo}</p>
                    <p className="text-xs text-slate-500">{r.desc}</p>
                  </div>
                  <ExportButton reporte={r.reporte} formato="xlsx" label="XLSX" />
                  <ExportButton reporte={r.reporte} formato="pdf" label="PDF" />
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
