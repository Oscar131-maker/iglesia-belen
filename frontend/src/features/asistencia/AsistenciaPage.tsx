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
import { descargarArchivo, fmtEtiqueta, fmtFecha } from "@/lib/download";

interface TipoCulto {
  id: string;
  nombre: string;
  clasificacion: string;
  dia_semana_oficial: number | null;
  cuenta_para_membresia: boolean;
  activo: boolean;
}

interface Culto {
  id: string;
  fecha: string;
  tipo_culto_id: string;
  tipo_culto_nombre: string;
  clasificacion: string;
  sociedad: string | null;
  observaciones: string | null;
  dia_semana: string;
}

interface Registro {
  id: string;
  numero_comprobante: number;
  orden_en_culto: number;
  observaciones: string | null;
  persona_id: string;
  fecha: string;
  dia_semana: string;
  sociedad: string | null;
  tipo_culto_nombre: string;
  clasificacion: string;
  nombres: string;
  apellidos: string;
  es_miembro: boolean;
}

interface Persona {
  id: string;
  nombres: string;
  apellidos: string;
}

const SOCIEDADES = ["adolescentes", "jovenes", "damas", "caballeros"];
const CLASIFICACIONES = ["ordinario", "especial", "sociedad", "sesion_negocios"];
const DIAS = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"];

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function cultoEtiqueta(c: Culto): string {
  return `${fmtFecha(c.fecha)} (${c.dia_semana}) — ${c.tipo_culto_nombre}${c.sociedad ? ` · ${c.sociedad}` : ""}`;
}

function useTiposCulto(soloActivos = true) {
  const { hasPermission } = useAuth();
  return useQuery({
    queryKey: ["asistencia", "tipos-culto", soloActivos],
    queryFn: async () => {
      const { data } = await axiosInstance.get<TipoCulto[]>("/asistencia/tipos-culto", {
        params: { solo_activos: soloActivos },
      });
      return data;
    },
    enabled: hasPermission("asistencia.ver"),
  });
}

function useCultos(filtros: Record<string, unknown> = {}) {
  const { hasPermission } = useAuth();
  return useQuery({
    queryKey: ["asistencia", "cultos", filtros],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Culto[]>("/asistencia/cultos", {
        params: filtros,
      });
      return data;
    },
    enabled: hasPermission("asistencia.ver"),
  });
}

function NuevoCultoForm({ onCreado }: { onCreado: (cultoId: string) => void }) {
  const queryClient = useQueryClient();
  const { data: tipos = [] } = useTiposCulto();
  const [fecha, setFecha] = useState(hoy());
  const [tipoCultoId, setTipoCultoId] = useState("");
  const [sociedad, setSociedad] = useState("");
  const [observaciones, setObservaciones] = useState("");

  const tipoSel = tipos.find((t) => t.id === tipoCultoId);
  const esSociedad = tipoSel?.clasificacion === "sociedad";

  const crear = useMutation({
    mutationFn: async () => {
      const { data } = await axiosInstance.post<Culto>("/asistencia/cultos", {
        fecha,
        tipo_culto_id: tipoCultoId,
        sociedad: esSociedad ? sociedad : null,
        observaciones: observaciones || null,
      });
      return data;
    },
    onSuccess: (culto) => {
      queryClient.invalidateQueries({ queryKey: ["asistencia", "cultos"] });
      onCreado(culto.id);
    },
  });

  return (
    <form
      className="flex flex-wrap items-end gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        crear.mutate();
      }}
    >
      <Field label="Fecha">
        <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
      </Field>
      <Field label="Tipo de culto">
        <Select required value={tipoCultoId} onChange={(e) => setTipoCultoId(e.target.value)}>
          <option value="">Seleccionar...</option>
          {tipos.map((t) => (
            <option key={t.id} value={t.id}>
              {t.nombre} ({fmtEtiqueta(t.clasificacion)})
            </option>
          ))}
        </Select>
      </Field>
      {esSociedad && (
        <Field label="Sociedad">
          <Select required value={sociedad} onChange={(e) => setSociedad(e.target.value)}>
            <option value="">Seleccionar...</option>
            {SOCIEDADES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </Select>
        </Field>
      )}
      <Field label="Observaciones">
        <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
      </Field>
      <Button type="submit" disabled={!tipoCultoId || crear.isPending}>
        Crear culto
      </Button>
      <ErrorText>
        {crear.isError ? "No se pudo crear el culto (verifique los datos)" : null}
      </ErrorText>
    </form>
  );
}

function TabRegistrar() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [cultoId, setCultoId] = useState("");
  const [persona, setPersona] = useState<Persona | null>(null);
  const [nombresNuevo, setNombresNuevo] = useState("");
  const [apellidosNuevo, setApellidosNuevo] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [ultimoNumero, setUltimoNumero] = useState<number | null>(null);
  const [mostrarNuevoCulto, setMostrarNuevoCulto] = useState(false);

  const { data: cultos = [] } = useCultos();
  const cultoSel = cultos.find((c) => c.id === cultoId);

  const { data: registros = [], isFetching } = useQuery({
    queryKey: ["asistencia", "registros", { culto_id: cultoId }],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Registro[]>("/asistencia/registros", {
        params: { culto_id: cultoId },
      });
      return data;
    },
    enabled: Boolean(cultoId) && hasPermission("asistencia.ver"),
  });

  const registrar = useMutation({
    mutationFn: async () => {
      const payload = persona
        ? { culto_id: cultoId, persona_id: persona.id, observaciones: observaciones || null }
        : {
            culto_id: cultoId,
            nombres_nuevo: nombresNuevo,
            apellidos_nuevo: apellidosNuevo,
            observaciones: observaciones || null,
          };
      const { data } = await axiosInstance.post<{ numero_comprobante: number }>(
        "/asistencia/registros",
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
      queryClient.invalidateQueries({ queryKey: ["asistencia", "registros"] });
    },
  });

  const eliminar = useMutation({
    mutationFn: async (registroId: string) => {
      await axiosInstance.delete(`/asistencia/registros/${registroId}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["asistencia", "registros"] }),
  });

  return (
    <div className="space-y-4">
      <Card title="Culto">
        <div className="flex max-w-xl items-end gap-3">
          <Field label="Seleccionar culto">
            <Select value={cultoId} onChange={(e) => setCultoId(e.target.value)}>
              <option value="">Seleccionar...</option>
              {cultos.map((c) => (
                <option key={c.id} value={c.id}>
                  {cultoEtiqueta(c)}
                </option>
              ))}
            </Select>
          </Field>
          <PermissionGate perm="asistencia.registrar">
            <Button variant="secondary" onClick={() => setMostrarNuevoCulto((v) => !v)}>
              {mostrarNuevoCulto ? "Cancelar" : "Nuevo culto"}
            </Button>
          </PermissionGate>
        </div>
        {mostrarNuevoCulto && (
          <div className="mt-3 border-t border-slate-100 pt-3">
            <NuevoCultoForm
              onCreado={(id) => {
                setCultoId(id);
                setMostrarNuevoCulto(false);
              }}
            />
          </div>
        )}
      </Card>

      {cultoSel && (
        <PermissionGate
          perm="asistencia.registrar"
          fallback={<p className="text-sm text-slate-500">Sin permiso para registrar asistencia.</p>}
        >
          <Card title={`Registrar asistencia — ${cultoEtiqueta(cultoSel)}`}>
            <div className="max-w-xl space-y-3">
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
                  <button
                    className="text-slate-500 underline"
                    onClick={() => setPersona(null)}
                  >
                    quitar
                  </button>
                </p>
              ) : (
                <div className="grid grid-cols-2 gap-3">
                  <Field label="Nombres (visita nueva)">
                    <Input
                      value={nombresNuevo}
                      onChange={(e) => setNombresNuevo(e.target.value)}
                    />
                  </Field>
                  <Field label="Apellidos (visita nueva)">
                    <Input
                      value={apellidosNuevo}
                      onChange={(e) => setApellidosNuevo(e.target.value)}
                    />
                  </Field>
                </div>
              )}
              <Field label="Observaciones">
                <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
              </Field>
              <div className="flex items-center gap-3">
                <Button
                  disabled={(!persona && (!nombresNuevo || !apellidosNuevo)) || registrar.isPending}
                  onClick={() => registrar.mutate()}
                >
                  {registrar.isPending ? "Registrando..." : "Registrar asistencia"}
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
        </PermissionGate>
      )}

      {cultoSel && (
        <Card title={`Registrados (${registros.length})`}>
          <SimpleTable headers={["Orden", "Nº Comp.", "Hermano", "Observaciones", ""]}>
            {isFetching ? (
              <EmptyRow colSpan={5}>Cargando...</EmptyRow>
            ) : registros.length === 0 ? (
              <EmptyRow colSpan={5} />
            ) : (
              registros.map((r) => (
                <tr key={r.id}>
                  <td className="px-3 py-2">{r.orden_en_culto}</td>
                  <td className="px-3 py-2">{r.numero_comprobante}</td>
                  <td className="px-3 py-2">
                    <Link to={`/personas/${r.persona_id}`} className="text-blue-700 hover:underline">
                      {r.nombres} {r.apellidos}
                    </Link>
                    {r.es_miembro && <span className="ml-2 text-xs text-blue-600">Miembro</span>}
                  </td>
                  <td className="px-3 py-2">{r.observaciones ?? "-"}</td>
                  <td className="px-3 py-2">
                    <PermissionGate perm="asistencia.registrar">
                      <Button
                        variant="danger"
                        disabled={eliminar.isPending}
                        onClick={() => eliminar.mutate(r.id)}
                      >
                        Quitar
                      </Button>
                    </PermissionGate>
                  </td>
                </tr>
              ))
            )}
          </SimpleTable>
        </Card>
      )}
    </div>
  );
}

function TabRegistros() {
  const { hasPermission } = useAuth();
  const queryClient = useQueryClient();
  const { data: tipos = [] } = useTiposCulto();
  const [nombre, setNombre] = useState("");
  const [tipoCultoId, setTipoCultoId] = useState("");
  const [clasificacion, setClasificacion] = useState("");
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");
  const [descargando, setDescargando] = useState(false);

  const filtros = {
    nombre: nombre || undefined,
    tipo_culto_id: tipoCultoId || undefined,
    clasificacion: clasificacion || undefined,
    fecha_desde: fechaDesde || undefined,
    fecha_hasta: fechaHasta || undefined,
    limit: 500,
  };

  const { data: registros = [], isFetching } = useQuery({
    queryKey: ["asistencia", "registros", filtros],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Registro[]>("/asistencia/registros", {
        params: filtros,
      });
      return data;
    },
    enabled: hasPermission("asistencia.ver"),
  });

  const eliminar = useMutation({
    mutationFn: async (registroId: string) => {
      await axiosInstance.delete(`/asistencia/registros/${registroId}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["asistencia", "registros"] }),
  });

  const puedeEditar = hasPermission("asistencia.registrar");

  return (
    <div className="space-y-4">
      <Card title="Filtros">
        <div className="flex flex-wrap items-end gap-3">
          <Field label="Nombre">
            <Input value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </Field>
          <Field label="Tipo de culto">
            <Select value={tipoCultoId} onChange={(e) => setTipoCultoId(e.target.value)}>
              <option value="">Todos</option>
              {tipos.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.nombre}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Clasificación">
            <Select value={clasificacion} onChange={(e) => setClasificacion(e.target.value)}>
              <option value="">Todas</option>
              {CLASIFICACIONES.map((c) => (
                <option key={c} value={c}>
                  {c}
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
                await descargarArchivo("/asistencia/registros/exportar", filtros, "asistencia.xlsx");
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
        headers={["Nº", "Fecha", "Día", "Hermano", "Tipo de culto", "Observaciones", ""]}
      >
        {isFetching ? (
          <EmptyRow colSpan={7}>Cargando...</EmptyRow>
        ) : registros.length === 0 ? (
          <EmptyRow colSpan={7} />
        ) : (
          registros.map((r) => (
            <tr key={r.id}>
              <td className="px-3 py-2">{r.numero_comprobante}</td>
              <td className="px-3 py-2">{fmtFecha(r.fecha)}</td>
              <td className="px-3 py-2">{r.dia_semana}</td>
              <td className="px-3 py-2">
                <Link to={`/personas/${r.persona_id}`} className="text-blue-700 hover:underline">
                  {r.nombres} {r.apellidos}
                </Link>
                {r.es_miembro && <span className="ml-2 text-xs text-blue-600">Miembro</span>}
              </td>
              <td className="px-3 py-2">
                {r.tipo_culto_nombre}
                {r.sociedad && <span className="text-slate-500"> · {r.sociedad}</span>}
              </td>
              <td className="px-3 py-2">{r.observaciones ?? "-"}</td>
              <td className="px-3 py-2">
                <div className="flex gap-2">
                  <Button
                    variant="secondary"
                    onClick={() =>
                      descargarArchivo(
                        `/asistencia/comprobantes/${r.numero_comprobante}/pdf`,
                        {},
                        `comprobante_${r.numero_comprobante}.pdf`,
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

function TabCultos() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { data: cultos = [], isFetching } = useCultos({ limit: 200 });

  const eliminar = useMutation({
    mutationFn: async (cultoId: string) => {
      await axiosInstance.delete(`/asistencia/cultos/${cultoId}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["asistencia", "cultos"] }),
  });

  return (
    <div className="space-y-4">
      <PermissionGate perm="asistencia.registrar">
        <Card title="Nuevo culto">
          <NuevoCultoForm onCreado={() => undefined} />
        </Card>
      </PermissionGate>
      <SimpleTable headers={["Fecha", "Día", "Tipo", "Sociedad", "Observaciones", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={6}>Cargando...</EmptyRow>
        ) : cultos.length === 0 ? (
          <EmptyRow colSpan={6} />
        ) : (
          cultos.map((c) => (
            <tr key={c.id}>
              <td className="px-3 py-2">{fmtFecha(c.fecha)}</td>
              <td className="px-3 py-2">{c.dia_semana}</td>
              <td className="px-3 py-2">
                {c.tipo_culto_nombre} <Badge>{fmtEtiqueta(c.clasificacion)}</Badge>
              </td>
              <td className="px-3 py-2">{c.sociedad ?? "-"}</td>
              <td className="px-3 py-2">{c.observaciones ?? "-"}</td>
              <td className="px-3 py-2">
                {hasPermission("asistencia.registrar") && (
                  <Button
                    variant="danger"
                    disabled={eliminar.isPending}
                    onClick={() => {
                      if (window.confirm("¿Eliminar este culto y sus registros?")) {
                        eliminar.mutate(c.id);
                      }
                    }}
                  >
                    Eliminar
                  </Button>
                )}
              </td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

function TabTiposCulto() {
  const queryClient = useQueryClient();
  const { data: tipos = [], isFetching } = useTiposCulto(false);
  const [nombre, setNombre] = useState("");
  const [clasificacion, setClasificacion] = useState("ordinario");
  const [diaSemana, setDiaSemana] = useState("");
  const [cuenta, setCuenta] = useState(true);

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/asistencia/tipos-culto", {
        nombre,
        clasificacion,
        dia_semana_oficial: diaSemana === "" ? null : Number(diaSemana),
        cuenta_para_membresia: cuenta,
      });
    },
    onSuccess: () => {
      setNombre("");
      queryClient.invalidateQueries({ queryKey: ["asistencia", "tipos-culto"] });
    },
  });

  const toggleActivo = useMutation({
    mutationFn: async (tipo: TipoCulto) => {
      await axiosInstance.put(`/asistencia/tipos-culto/${tipo.id}`, { activo: !tipo.activo });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["asistencia", "tipos-culto"] }),
  });

  return (
    <div className="space-y-4">
      <Card title="Nuevo tipo de culto">
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            crear.mutate();
          }}
        >
          <Field label="Nombre">
            <Input required value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </Field>
          <Field label="Clasificación">
            <Select value={clasificacion} onChange={(e) => setClasificacion(e.target.value)}>
              {CLASIFICACIONES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Día oficial">
            <Select value={diaSemana} onChange={(e) => setDiaSemana(e.target.value)}>
              <option value="">Sin día fijo</option>
              {DIAS.map((d, i) => (
                <option key={d} value={i}>
                  {d}
                </option>
              ))}
            </Select>
          </Field>
          <label className="flex items-center gap-2 pb-1.5 text-sm text-slate-700">
            <input type="checkbox" checked={cuenta} onChange={(e) => setCuenta(e.target.checked)} />
            Cuenta para membresía
          </label>
          <Button type="submit" disabled={crear.isPending}>
            Crear
          </Button>
          <ErrorText>{crear.isError ? "No se pudo crear" : null}</ErrorText>
        </form>
      </Card>

      <SimpleTable headers={["Nombre", "Clasificación", "Día oficial", "Cuenta membresía", "Estado", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={6}>Cargando...</EmptyRow>
        ) : tipos.length === 0 ? (
          <EmptyRow colSpan={6} />
        ) : (
          tipos.map((t) => (
            <tr key={t.id}>
              <td className="px-3 py-2">{t.nombre}</td>
              <td className="px-3 py-2"><Badge>{fmtEtiqueta(t.clasificacion)}</Badge></td>
              <td className="px-3 py-2">
                {t.dia_semana_oficial !== null ? DIAS[t.dia_semana_oficial] : "-"}
              </td>
              <td className="px-3 py-2">{t.cuenta_para_membresia ? "Sí" : "No"}</td>
              <td className="px-3 py-2">
                {t.activo ? <Badge color="green">Activo</Badge> : <Badge>Inactivo</Badge>}
              </td>
              <td className="px-3 py-2">
                <Button
                  variant="secondary"
                  disabled={toggleActivo.isPending}
                  onClick={() => toggleActivo.mutate(t)}
                >
                  {t.activo ? "Desactivar" : "Activar"}
                </Button>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

interface NombreUnico {
  id: string;
  nombres: string;
  apellidos: string;
  es_miembro: boolean;
  total_registros: number;
  comprobantes: number[];
  ultima_asistencia: string | null;
}

function TabNombres() {
  const { data: nombres = [], isFetching } = useQuery({
    queryKey: ["asistencia", "nombres"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<NombreUnico[]>("/asistencia/nombres");
      return data;
    },
  });

  return (
    <div className="space-y-4">
      <p className="text-sm text-slate-500">
        Nombres únicos acumulados del historial de asistencia. Para unificar duplicados
        use la fusión de personas en la sección Personas.
      </p>
      <SimpleTable headers={["Nombre", "Tipo", "Registros", "Comprobantes", "Última asistencia"]}>
        {isFetching ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : nombres.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          nombres.map((n) => (
            <tr key={n.id}>
              <td className="px-3 py-2">
                <Link to={`/personas/${n.id}`} className="text-blue-700 hover:underline">
                  {n.nombres} {n.apellidos}
                </Link>
              </td>
              <td className="px-3 py-2">
                {n.es_miembro ? <Badge color="blue">Miembro</Badge> : <Badge>Visita</Badge>}
              </td>
              <td className="px-3 py-2 text-center">{n.total_registros}</td>
              <td className="px-3 py-2 text-xs text-slate-500">
                {n.comprobantes.slice(-5).join(", ")}
                {n.comprobantes.length > 5 && ` (+${n.comprobantes.length - 5})`}
              </td>
              <td className="px-3 py-2">{n.ultima_asistencia ? fmtFecha(n.ultima_asistencia) : "-"}</td>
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
  { id: "nombres", label: "Nombres acumulados" },
  { id: "cultos", label: "Cultos" },
  { id: "tipos", label: "Tipos de culto", perm: "asistencia.administrar" },
] as const;

export function AsistenciaPage() {
  const { hasPermission } = useAuth();
  const [tab, setTab] = useState<string>("registrar");
  const tabs = TABS.filter((t) => !("perm" in t && t.perm) || hasPermission(t.perm as string));

  return (
    <div className="space-y-4">
      <PageHeader title="Asistencia" />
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
      {tab === "registrar" && <TabRegistrar />}
      {tab === "registros" && <TabRegistros />}
      {tab === "nombres" && <TabNombres />}
      {tab === "cultos" && <TabCultos />}
      {tab === "tipos" && <TabTiposCulto />}
    </div>
  );
}
