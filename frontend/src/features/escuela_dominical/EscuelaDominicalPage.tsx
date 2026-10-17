import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { PersonaCombobox } from "@/components/PersonaCombobox";
import { PermissionGate } from "@/components/PermissionGate";
import { useAuth } from "@/features/auth/useAuth";
import {
  Badge,
  Button,
  Card,
  EmptyRow,
  ErrorText,
  Field,
  Input,
  PageHeader,
  Select,
  SimpleTable,
} from "@/components/ui";
import { cn } from "@/lib/utils";
import { descargarArchivo, fmtFecha } from "@/lib/download";

interface Clase {
  id: string;
  nombre: string;
  activo: boolean;
}

interface RegistroED {
  id: string;
  numero_comprobante: number;
  orden_en_sesion: number;
  persona_id: string;
  fecha: string;
  tiempo: string;
  clase_nombre: string;
  nombres: string;
  apellidos: string;
  es_miembro: boolean;
  capitulos_leidos: number;
  biblia: boolean;
  personas_evangelizadas: number;
  observaciones: string | null;
}

interface FilaMensual {
  clase_nombre: string;
  tiempo: string;
  total_asistencia: number;
  total_capitulos: number;
  total_con_biblia: number;
  total_evangelizados: number;
}

interface Persona {
  id: string;
  nombres: string;
  apellidos: string;
}

const TIEMPOS = ["8AM", "9:30AM", "UNIDA"];
const MESES = [
  "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
  "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
];

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function useClases() {
  const { hasPermission } = useAuth();
  return useQuery({
    queryKey: ["escuela-dominical", "clases"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Clase[]>("/escuela-dominical/clases");
      return data;
    },
    enabled: hasPermission("escuela_dominical.ver"),
  });
}

function TabRegistrar() {
  const queryClient = useQueryClient();
  const { data: clases = [] } = useClases();
  const [fecha, setFecha] = useState(hoy());
  const [tiempo, setTiempo] = useState(TIEMPOS[0]);
  const [claseId, setClaseId] = useState("");
  const [persona, setPersona] = useState<Persona | null>(null);
  const [nombresNuevo, setNombresNuevo] = useState("");
  const [apellidosNuevo, setApellidosNuevo] = useState("");
  const [capitulos, setCapitulos] = useState("0");
  const [biblia, setBiblia] = useState(false);
  const [evangelizadas, setEvangelizadas] = useState("0");
  const [observaciones, setObservaciones] = useState("");
  const [ultimoNumero, setUltimoNumero] = useState<number | null>(null);

  const registrar = useMutation({
    mutationFn: async () => {
      const base = {
        fecha,
        tiempo,
        clase_id: claseId,
        capitulos_leidos: Number(capitulos) || 0,
        biblia,
        personas_evangelizadas: Number(evangelizadas) || 0,
        observaciones: observaciones || null,
      };
      const payload = persona
        ? { ...base, persona_id: persona.id }
        : { ...base, nombres_nuevo: nombresNuevo, apellidos_nuevo: apellidosNuevo };
      const { data } = await axiosInstance.post<{ numero_comprobante: number }>(
        "/escuela-dominical/registros",
        payload
      );
      return data;
    },
    onSuccess: (data) => {
      setUltimoNumero(data.numero_comprobante);
      setPersona(null);
      setNombresNuevo("");
      setApellidosNuevo("");
      setObservaciones("");
      queryClient.invalidateQueries({ queryKey: ["escuela-dominical", "registros"] });
    },
  });

  return (
    <Card title="Registrar asistencia a Escuela Dominical">
      <div className="max-w-2xl space-y-3">
        <div className="grid grid-cols-3 gap-3">
          <Field label="Fecha">
            <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
          </Field>
          <Field label="Tiempo">
            <Select value={tiempo} onChange={(e) => setTiempo(e.target.value)}>
              {TIEMPOS.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Clase">
            <Select required value={claseId} onChange={(e) => setClaseId(e.target.value)}>
              <option value="">Seleccionar...</option>
              {clases.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nombre}
                </option>
              ))}
            </Select>
          </Field>
        </div>

        <Field label="Hermano (búsqueda rápida)">
          <PersonaCombobox
            onSelect={(p) => {
              setPersona(p);
              setNombresNuevo("");
              setApellidosNuevo("");
            }}
            placeholder="Escriba el nombre..."
          />
        </Field>
        {persona ? (
          <p className="text-sm">
            Seleccionado: <b>{persona.nombres} {persona.apellidos}</b>{" "}
            <button className="text-slate-500 underline" onClick={() => setPersona(null)}>
              quitar
            </button>
          </p>
        ) : (
          <div className="grid grid-cols-2 gap-3">
            <Field label="Nombres (visita nueva)">
              <Input value={nombresNuevo} onChange={(e) => setNombresNuevo(e.target.value)} />
            </Field>
            <Field label="Apellidos (visita nueva)">
              <Input value={apellidosNuevo} onChange={(e) => setApellidosNuevo(e.target.value)} />
            </Field>
          </div>
        )}

        <div className="grid grid-cols-3 gap-3">
          <Field label="Capítulos leídos">
            <Input
              type="number"
              min="0"
              value={capitulos}
              onChange={(e) => setCapitulos(e.target.value)}
            />
          </Field>
          <Field label="Personas evangelizadas">
            <Input
              type="number"
              min="0"
              value={evangelizadas}
              onChange={(e) => setEvangelizadas(e.target.value)}
            />
          </Field>
          <label className="flex items-end gap-2 pb-1.5 text-sm text-slate-700">
            <input type="checkbox" checked={biblia} onChange={(e) => setBiblia(e.target.checked)} />
            Trajo Biblia
          </label>
        </div>

        <Field label="Observaciones">
          <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
        </Field>

        <div className="flex items-center gap-3">
          <Button
            disabled={
              !claseId || (!persona && (!nombresNuevo || !apellidosNuevo)) || registrar.isPending
            }
            onClick={() => registrar.mutate()}
          >
            {registrar.isPending ? "Registrando..." : "Registrar"}
          </Button>
          {ultimoNumero !== null && (
            <span className="text-sm text-green-700">
              Comprobante Nº <b>{ultimoNumero}</b>
            </span>
          )}
          <ErrorText>{registrar.isError ? "No se pudo registrar" : null}</ErrorText>
        </div>
      </div>
    </Card>
  );
}

function TabRegistros() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const { data: clases = [] } = useClases();
  const [nombre, setNombre] = useState("");
  const [tiempo, setTiempo] = useState("");
  const [claseId, setClaseId] = useState("");
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");
  const [descargando, setDescargando] = useState(false);

  const filtros = {
    nombre: nombre || undefined,
    tiempo: tiempo || undefined,
    clase_id: claseId || undefined,
    fecha_desde: fechaDesde || undefined,
    fecha_hasta: fechaHasta || undefined,
    limit: 500,
  };

  const { data: registros = [], isFetching } = useQuery({
    queryKey: ["escuela-dominical", "registros", filtros],
    queryFn: async () => {
      const { data } = await axiosInstance.get<RegistroED[]>("/escuela-dominical/registros", {
        params: filtros,
      });
      return data;
    },
    enabled: hasPermission("escuela_dominical.ver"),
  });

  const eliminar = useMutation({
    mutationFn: async (registroId: string) => {
      await axiosInstance.delete(`/escuela-dominical/registros/${registroId}`);
    },
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["escuela-dominical", "registros"] }),
  });

  const puedeEditar = hasPermission("escuela_dominical.registrar");

  return (
    <div className="space-y-4">
      <Card title="Filtros">
        <div className="flex flex-wrap items-end gap-3">
          <Field label="Nombre">
            <Input value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </Field>
          <Field label="Tiempo">
            <Select value={tiempo} onChange={(e) => setTiempo(e.target.value)}>
              <option value="">Todos</option>
              {TIEMPOS.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Clase">
            <Select value={claseId} onChange={(e) => setClaseId(e.target.value)}>
              <option value="">Todas</option>
              {clases.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.nombre}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Desde">
            <Input type="date" value={fechaDesde} onChange={(e) => setFechaDesde(e.target.value)} />
          </Field>
          <Field label="Hasta">
            <Input type="date" value={fechaHasta} onChange={(e) => setFechaHasta(e.target.value)} />
          </Field>
          <Button
            variant="secondary"
            disabled={descargando}
            onClick={async () => {
              setDescargando(true);
              try {
                await descargarArchivo(
                  "/escuela-dominical/registros/exportar",
                  filtros,
                  "escuela_dominical.xlsx"
                );
              } finally {
                setDescargando(false);
              }
            }}
          >
            {descargando ? "Generando..." : "Exportar XLSX"}
          </Button>
        </div>
      </Card>

      <SimpleTable
        headers={["Nº", "Fecha", "Tiempo", "Clase", "Hermano", "Capítulos", "Biblia", "Evang.", "Obs.", ""]}
      >
        {isFetching ? (
          <EmptyRow colSpan={10}>Cargando...</EmptyRow>
        ) : registros.length === 0 ? (
          <EmptyRow colSpan={10} />
        ) : (
          registros.map((r) => (
            <tr key={r.id}>
              <td className="px-3 py-2">{r.numero_comprobante}</td>
              <td className="px-3 py-2">{fmtFecha(r.fecha)}</td>
              <td className="px-3 py-2">{r.tiempo}</td>
              <td className="px-3 py-2">{r.clase_nombre}</td>
              <td className="px-3 py-2">
                <Link to={`/personas/${r.persona_id}`} className="text-blue-700 hover:underline">
                  {r.nombres} {r.apellidos}
                </Link>
                {r.es_miembro && <span className="ml-2 text-xs text-blue-600">Miembro</span>}
              </td>
              <td className="px-3 py-2">{r.capitulos_leidos}</td>
              <td className="px-3 py-2">{r.biblia ? "Sí" : "No"}</td>
              <td className="px-3 py-2">{r.personas_evangelizadas}</td>
              <td className="px-3 py-2">{r.observaciones ?? "-"}</td>
              <td className="px-3 py-2">
                <div className="flex gap-2">
                  <Button
                    variant="secondary"
                    onClick={() =>
                      descargarArchivo(
                        `/escuela-dominical/comprobantes/${r.numero_comprobante}/pdf`,
                        {},
                        `comprobante_ed_${r.numero_comprobante}.pdf`,
                        true
                      )
                    }
                  >
                    PDF
                  </Button>
                  {puedeEditar && (
                    <Button
                      variant="danger"
                      disabled={eliminar.isPending}
                      onClick={() => eliminar.mutate(r.id)}
                    >
                      Eliminar
                    </Button>
                  )}
                </div>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

function TabReporteMensual() {
  const { hasPermission } = useAuth();
  const ahora = new Date();
  const [anio, setAnio] = useState(String(ahora.getFullYear()));
  const [mes, setMes] = useState(String(ahora.getMonth() + 1));

  const { data: filas = [], isFetching } = useQuery({
    queryKey: ["escuela-dominical", "reporte-mensual", anio, mes],
    queryFn: async () => {
      const { data } = await axiosInstance.get<FilaMensual[]>(
        "/escuela-dominical/reportes/mensual",
        { params: { anio: Number(anio), mes: Number(mes) } }
      );
      return data;
    },
    enabled: hasPermission("escuela_dominical.ver") && Boolean(anio) && Boolean(mes),
  });

  return (
    <div className="space-y-4">
      <Card title="Reporte mensual">
        <div className="flex max-w-md items-end gap-3">
          <Field label="Año">
            <Input
              type="number"
              min="2000"
              max="2100"
              value={anio}
              onChange={(e) => setAnio(e.target.value)}
            />
          </Field>
          <Field label="Mes">
            <Select value={mes} onChange={(e) => setMes(e.target.value)}>
              {MESES.map((m, i) => (
                <option key={m} value={i + 1}>
                  {m}
                </option>
              ))}
            </Select>
          </Field>
        </div>
      </Card>
      <SimpleTable headers={["Clase", "Tiempo", "Asistencia", "Capítulos", "Con Biblia", "Evangelizados"]}>
        {isFetching ? (
          <EmptyRow colSpan={6}>Cargando...</EmptyRow>
        ) : filas.length === 0 ? (
          <EmptyRow colSpan={6}>Sin datos para el período</EmptyRow>
        ) : (
          filas.map((f, i) => (
            <tr key={i}>
              <td className="px-3 py-2">{f.clase_nombre}</td>
              <td className="px-3 py-2">{f.tiempo}</td>
              <td className="px-3 py-2">{f.total_asistencia}</td>
              <td className="px-3 py-2">{f.total_capitulos}</td>
              <td className="px-3 py-2">{f.total_con_biblia}</td>
              <td className="px-3 py-2">{f.total_evangelizados}</td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

function TabClases() {
  const queryClient = useQueryClient();
  const { data: clases = [], isFetching } = useClases();
  const [nombre, setNombre] = useState("");

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/escuela-dominical/clases", { nombre });
    },
    onSuccess: () => {
      setNombre("");
      queryClient.invalidateQueries({ queryKey: ["escuela-dominical", "clases"] });
    },
  });

  return (
    <div className="space-y-4">
      <Card title="Nueva clase">
        <form
          className="flex max-w-md items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            crear.mutate();
          }}
        >
          <Field label="Nombre">
            <Input required value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </Field>
          <Button type="submit" disabled={crear.isPending}>
            Crear
          </Button>
          <ErrorText>{crear.isError ? "No se pudo crear (¿nombre duplicado?)" : null}</ErrorText>
        </form>
      </Card>
      <SimpleTable headers={["Nombre", "Estado"]}>
        {isFetching ? (
          <EmptyRow colSpan={2}>Cargando...</EmptyRow>
        ) : clases.length === 0 ? (
          <EmptyRow colSpan={2} />
        ) : (
          clases.map((c) => (
            <tr key={c.id}>
              <td className="px-3 py-2">{c.nombre}</td>
              <td className="px-3 py-2">
                {c.activo ? <Badge color="green">Activa</Badge> : <Badge>Inactiva</Badge>}
              </td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

const TABS = [
  { id: "registrar", label: "Registrar" },
  { id: "registros", label: "Registros" },
  { id: "mensual", label: "Reporte mensual" },
  { id: "clases", label: "Clases", perm: "escuela_dominical.administrar" },
] as const;

export function EscuelaDominicalPage() {
  const { hasPermission } = useAuth();
  const [tab, setTab] = useState<string>("registrar");
  const tabs = TABS.filter((t) => !("perm" in t && t.perm) || hasPermission(t.perm as string));

  return (
    <div className="space-y-4">
      <PageHeader title="Escuela Dominical" />
      <div className="flex gap-1 border-b border-slate-200">
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={cn(
              "rounded-t px-3 py-1.5 text-sm",
              tab === t.id
                ? "border border-b-0 border-slate-200 bg-white font-medium text-slate-800"
                : "text-slate-500 hover:text-slate-700"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>
      {tab === "registrar" && (
        <PermissionGate
          perm="escuela_dominical.registrar"
          fallback={<p className="text-sm text-slate-500">Sin permiso para registrar.</p>}
        >
          <TabRegistrar />
        </PermissionGate>
      )}
      {tab === "registros" && <TabRegistros />}
      {tab === "mensual" && <TabReporteMensual />}
      {tab === "clases" && <TabClases />}
    </div>
  );
}
