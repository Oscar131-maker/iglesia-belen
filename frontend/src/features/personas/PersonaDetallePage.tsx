import { useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { PermissionGate } from "@/components/PermissionGate";
import { PersonaCombobox } from "@/components/PersonaCombobox";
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
import { descargarArchivo, fmtEtiqueta, fmtFecha, fmtFechaHora } from "@/lib/download";

interface Persona {
  id: string;
  codigo_miembro: number | null;
  nombres: string;
  apellidos: string;
  nombre_corto: string | null;
  cedula: string | null;
  fecha_nacimiento: string | null;
  sexo: string | null;
  estado_civil: string | null;
  nacionalidad: string | null;
  telefono: string | null;
  email: string | null;
  direccion: string | null;
  barrio: string | null;
  area: string | null;
  municipio: string | null;
  departamento: string | null;
  dones: string[];
  forma_ingreso: string | null;
  fecha_ingreso: string | null;
  fecha_conversion: string | null;
  fecha_bautismo: string | null;
  iglesia_bautismo: string | null;
  iglesia_procedencia: string | null;
  observaciones: string | null;
  es_miembro: boolean;
  campo_id: string | null;
  foto_path: string | null;
  edad: number | null;
  categoria: string | null;
}

interface Membresia {
  persona_id: string;
  estado: string;
  categoria: string | null;
  porcentaje_asistencia: number | null;
  inasistencias_consecutivas: number;
  en_proceso_disciplinario: boolean;
  en_restauracion: boolean;
  motivo_baja: string | null;
  fecha_baja: string | null;
  inicio_restauracion: string | null;
  fecha_restauracion: string | null;
  actualizado_en: string;
}

interface HistorialItem {
  id: string;
  estado_anterior: string;
  estado_nuevo: string;
  fecha: string;
}

interface TipoCargo {
  id: string;
  nombre: string;
  tipo: string;
  activo: boolean;
}

interface Asignacion {
  id: string;
  tipo_cargo_nombre: string;
  tipo_cargo_tipo: string;
  asignacion_especifica: string | null;
  dependencia: string | null;
  lider_nombres: string | null;
  lider_apellidos: string | null;
  fecha_inicio: string;
  fecha_fin: string | null;
  motivo_finalizacion: string | null;
  suspendido: boolean;
}

interface Comprobante {
  id: string;
  persona_id: string;
  tipo_codigo: string;
  monto: string;
  fecha: string;
  numero_comprobante: number;
}

interface CatalogoValor {
  id: string;
  codigo: string;
  etiqueta: string;
}

interface Vinculo {
  id: string;
  otro_id: string;
  parentesco: string;
  inverso: boolean;
  familiar_nombres: string;
  familiar_apellidos: string;
}

interface Justificacion {
  id: string;
  fecha_notificacion: string;
  fecha_desde: string;
  fecha_hasta: string;
  motivo: string;
  comentarios: string | null;
}

interface RegistroAsistencia {
  id: string;
  numero_comprobante: number;
  fecha: string;
  tipo_culto_nombre: string;
  observaciones: string | null;
}

interface Campo {
  id: string;
  nombre: string;
  activo: boolean;
}

const ESTADO_COLORS: Record<string, "green" | "amber" | "red" | "slate" | "blue"> = {
  activo: "green",
  inactivo: "amber",
  disciplina: "red",
  restauracion: "amber",
  baja: "red",
};

const MOTIVOS_JUSTIFICACION = ["estudio", "trabajo", "enfermedad", "distancia", "viaje", "otros"];
const MOTIVOS_BAJA = ["ausencia", "traslado", "fallecimiento", "retiro", "otros"];
const PARENTESCOS = [
  "papa", "mama", "conyuge", "hijo", "hija", "abuelo", "abuela", "nieto", "nieta",
  "hermano", "hermana", "sobrino", "sobrina", "primo", "prima", "tio", "tia",
];

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function campoPersona(campoId: string | null, campos: Campo[]): string {
  if (!campoId) return "-";
  return campos.find((c) => c.id === campoId)?.nombre ?? campoId;
}

// ---------------------------------------------------------------------------
// Datos personales (vista + edición completa)
// ---------------------------------------------------------------------------

const SEXOS = ["varon", "mujer"];
const ESTADOS_CIVILES = ["casado", "soltero", "viudo", "divorciado", "union_hecho"];
const AREAS = ["dentro", "fuera"];
const FORMAS_INGRESO = ["bautismo", "carta_traslado", "activacion"];

function DatosPersonalesCard({ persona, campos }: { persona: Persona; campos: Campo[] }) {
  const queryClient = useQueryClient();
  const [editando, setEditando] = useState(false);
  const [form, setForm] = useState<Record<string, string | boolean | string[]>>({});
  const { data: donesCatalogo = [] } = useQuery({
    queryKey: ["catalogos", "don_espiritual"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<CatalogoValor[]>("/catalogos/don_espiritual");
      return data;
    },
  });

  const guardar = useMutation({
    mutationFn: async () => {
      const body: Record<string, unknown> = {};
      for (const [k, v] of Object.entries(form)) {
        body[k] = v === "" ? null : v;
      }
      await axiosInstance.put(`/personas/${persona.id}`, body);
    },
    onSuccess: () => {
      setEditando(false);
      queryClient.invalidateQueries({ queryKey: ["personas", "detalle", persona.id] });
      queryClient.invalidateQueries({ queryKey: ["personas", "lista"] });
    },
  });

  function abrirEdicion() {
    setForm({
      nombres: persona.nombres,
      apellidos: persona.apellidos,
      nombre_corto: persona.nombre_corto ?? "",
      cedula: persona.cedula ?? "",
      fecha_nacimiento: persona.fecha_nacimiento ?? "",
      sexo: persona.sexo ?? "",
      estado_civil: persona.estado_civil ?? "",
      nacionalidad: persona.nacionalidad ?? "",
      telefono: persona.telefono ?? "",
      email: persona.email ?? "",
      direccion: persona.direccion ?? "",
      barrio: persona.barrio ?? "",
      area: persona.area ?? "",
      municipio: persona.municipio ?? "",
      departamento: persona.departamento ?? "",
      forma_ingreso: persona.forma_ingreso ?? "",
      fecha_ingreso: persona.fecha_ingreso ?? "",
      fecha_conversion: persona.fecha_conversion ?? "",
      fecha_bautismo: persona.fecha_bautismo ?? "",
      iglesia_bautismo: persona.iglesia_bautismo ?? "",
      iglesia_procedencia: persona.iglesia_procedencia ?? "",
      observaciones: persona.observaciones ?? "",
      es_miembro: persona.es_miembro,
      campo_id: persona.campo_id ?? "",
      dones: persona.dones,
    });
    setEditando(true);
  }

  function set(campo: string, valor: string | boolean | string[]) {
    setForm((f) => ({ ...f, [campo]: valor }));
  }

  function toggleDon(codigo: string) {
    const actuales = (form.dones as string[]) ?? [];
    set(
      "dones",
      actuales.includes(codigo)
        ? actuales.filter((d) => d !== codigo)
        : [...actuales, codigo]
    );
  }

  const filas: [string, string | null][] = [
    ["Código", persona.codigo_miembro !== null ? String(persona.codigo_miembro) : null],
    ["Nombre corto", persona.nombre_corto],
    ["Cédula", persona.cedula],
    ["Sexo", fmtEtiqueta(persona.sexo) !== "-" ? fmtEtiqueta(persona.sexo) : null],
    ["Estado civil", fmtEtiqueta(persona.estado_civil) !== "-" ? fmtEtiqueta(persona.estado_civil) : null],
    ["Nacionalidad", persona.nacionalidad],
    ["Teléfono", persona.telefono],
    ["Email", persona.email],
    ["Dirección", persona.direccion],
    ["Barrio", persona.barrio],
    ["Área", fmtEtiqueta(persona.area) !== "-" ? fmtEtiqueta(persona.area) : null],
    ["Municipio", persona.municipio],
    ["Departamento", persona.departamento],
    ["Campo eclesiástico", campoPersona(persona.campo_id, campos)],
    ["Dones", persona.dones.length > 0 ? persona.dones.map(fmtEtiqueta).join(", ") : null],
  ];
  const eclesiastico: [string, string | null][] = [
    ["Forma de ingreso", fmtEtiqueta(persona.forma_ingreso) !== "-" ? fmtEtiqueta(persona.forma_ingreso) : null],
    ["Fecha de ingreso", fmtFecha(persona.fecha_ingreso)],
    ["Fecha de conversión", fmtFecha(persona.fecha_conversion)],
    ["Fecha de bautismo", fmtFecha(persona.fecha_bautismo)],
    ["Iglesia de bautismo", persona.iglesia_bautismo],
    ["Iglesia de procedencia", persona.iglesia_procedencia],
    ["Observaciones", persona.observaciones],
  ];

  return (
    <Card
      title="Datos personales"
      className="relative"
    >
      <PermissionGate perm="personas.editar">
        {!editando && (
          <Button
            variant="secondary"
            className="absolute right-4 top-4"
            onClick={abrirEdicion}
          >
            Editar
          </Button>
        )}
      </PermissionGate>

      {!editando ? (
        <div className="grid grid-cols-1 gap-x-8 gap-y-1 text-sm sm:grid-cols-2 lg:grid-cols-3">
          {[...filas, ...eclesiastico].map(([etiqueta, valor]) => (
            <p key={etiqueta} className="py-1">
              <span className="text-slate-500">{etiqueta}: </span>
              {valor ?? "-"}
            </p>
          ))}
        </div>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            guardar.mutate();
          }}
          className="space-y-4"
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Nombres *">
              <Input required value={form.nombres as string} onChange={(e) => set("nombres", e.target.value)} />
            </Field>
            <Field label="Apellidos *">
              <Input required value={form.apellidos as string} onChange={(e) => set("apellidos", e.target.value)} />
            </Field>
            <Field label="Nombre corto">
              <Input value={form.nombre_corto as string} onChange={(e) => set("nombre_corto", e.target.value)} />
            </Field>
            <Field label="Cédula">
              <Input value={form.cedula as string} onChange={(e) => set("cedula", e.target.value)} />
            </Field>
            <Field label="Fecha de nacimiento">
              <Input type="date" value={form.fecha_nacimiento as string} onChange={(e) => set("fecha_nacimiento", e.target.value)} />
            </Field>
            <Field label="Sexo">
              <Select value={form.sexo as string} onChange={(e) => set("sexo", e.target.value)}>
                <option value="">-</option>
                {SEXOS.map((s) => <option key={s} value={s}>{fmtEtiqueta(s)}</option>)}
              </Select>
            </Field>
            <Field label="Estado civil">
              <Select value={form.estado_civil as string} onChange={(e) => set("estado_civil", e.target.value)}>
                <option value="">-</option>
                {ESTADOS_CIVILES.map((s) => <option key={s} value={s}>{fmtEtiqueta(s)}</option>)}
              </Select>
            </Field>
            <Field label="Nacionalidad">
              <Input value={form.nacionalidad as string} onChange={(e) => set("nacionalidad", e.target.value)} />
            </Field>
            <Field label="Teléfono">
              <Input value={form.telefono as string} onChange={(e) => set("telefono", e.target.value)} />
            </Field>
            <Field label="Email">
              <Input type="email" value={form.email as string} onChange={(e) => set("email", e.target.value)} />
            </Field>
            <Field label="Dirección">
              <Input value={form.direccion as string} onChange={(e) => set("direccion", e.target.value)} />
            </Field>
            <Field label="Barrio/colonia">
              <Input value={form.barrio as string} onChange={(e) => set("barrio", e.target.value)} />
            </Field>
            <Field label="Área">
              <Select value={form.area as string} onChange={(e) => set("area", e.target.value)}>
                <option value="">-</option>
                {AREAS.map((a) => <option key={a} value={a}>{a === "dentro" ? "Dentro del barrio" : "Fuera del barrio"}</option>)}
              </Select>
            </Field>
            <Field label="Municipio">
              <Input value={form.municipio as string} onChange={(e) => set("municipio", e.target.value)} />
            </Field>
            <Field label="Departamento">
              <Input value={form.departamento as string} onChange={(e) => set("departamento", e.target.value)} />
            </Field>
            <Field label="Campo eclesiástico">
              <Select value={form.campo_id as string} onChange={(e) => set("campo_id", e.target.value)}>
                <option value="">-</option>
                {campos.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
              </Select>
            </Field>
          </div>

          <div className="border-t border-slate-100 pt-3">
            <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Información eclesiástica</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
              <Field label="Forma de ingreso">
                <Select value={form.forma_ingreso as string} onChange={(e) => set("forma_ingreso", e.target.value)}>
                  <option value="">-</option>
                  {FORMAS_INGRESO.map((f) => <option key={f} value={f}>{fmtEtiqueta(f)}</option>)}
                </Select>
              </Field>
              <Field label="Fecha de ingreso">
                <Input type="date" value={form.fecha_ingreso as string} onChange={(e) => set("fecha_ingreso", e.target.value)} />
              </Field>
              <Field label="Fecha de conversión">
                <Input type="date" value={form.fecha_conversion as string} onChange={(e) => set("fecha_conversion", e.target.value)} />
              </Field>
              <Field label="Fecha de bautismo">
                <Input type="date" value={form.fecha_bautismo as string} onChange={(e) => set("fecha_bautismo", e.target.value)} />
              </Field>
              <Field label="Iglesia de bautismo">
                <Input value={form.iglesia_bautismo as string} onChange={(e) => set("iglesia_bautismo", e.target.value)} />
              </Field>
              <Field label="Iglesia de procedencia">
                <Input value={form.iglesia_procedencia as string} onChange={(e) => set("iglesia_procedencia", e.target.value)} />
              </Field>
              <Field label="Observaciones">
                <Input value={form.observaciones as string} onChange={(e) => set("observaciones", e.target.value)} />
              </Field>
              <Field label="Miembro">
                <Select value={form.es_miembro ? "si" : "no"} onChange={(e) => set("es_miembro", e.target.value === "si")}>
                  <option value="no">No</option>
                  <option value="si">Sí</option>
                </Select>
              </Field>
            </div>
          </div>

          {donesCatalogo.length > 0 && (
            <div className="border-t border-slate-100 pt-3">
              <p className="mb-2 text-xs font-semibold uppercase text-slate-500">Dones espirituales</p>
              <div className="flex flex-wrap gap-3">
                {donesCatalogo.map((d) => (
                  <label key={d.id} className="flex items-center gap-1.5 text-sm">
                    <input
                      type="checkbox"
                      checked={(form.dones as string[]).includes(d.codigo)}
                      onChange={() => toggleDon(d.codigo)}
                    />
                    {d.etiqueta}
                  </label>
                ))}
              </div>
            </div>
          )}

          <div className="flex gap-2 border-t border-slate-100 pt-3">
            <Button type="submit" disabled={guardar.isPending}>
              {guardar.isPending ? "Guardando..." : "Guardar"}
            </Button>
            <Button variant="secondary" onClick={() => setEditando(false)}>
              Cancelar
            </Button>
            <ErrorText>{guardar.isError ? "No se pudo guardar" : null}</ErrorText>
          </div>
        </form>
      )}
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Membresía
// ---------------------------------------------------------------------------

function MembresiaCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [motivoBaja, setMotivoBaja] = useState("");
  const [verHistorial, setVerHistorial] = useState(false);

  const { data } = useQuery({
    queryKey: ["membresia", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Membresia>(`/membresia/${personaId}`);
      return data;
    },
    enabled: hasPermission("membresia.ver"),
  });

  const { data: historial = [] } = useQuery({
    queryKey: ["membresia", personaId, "historial"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<HistorialItem[]>(
        `/membresia/${personaId}/historial`
      );
      return data;
    },
    enabled: hasPermission("membresia.ver") && verHistorial,
  });

  const accion = useMutation({
    mutationFn: async (accion: { tipo: string; motivo?: string }) => {
      await axiosInstance.post(`/membresia/${personaId}/${accion.tipo}`, accion.motivo ? { motivo: accion.motivo } : undefined);
    },
    onSuccess: () => {
      setMotivoBaja("");
      queryClient.invalidateQueries({ queryKey: ["membresia", personaId] });
    },
  });

  if (!hasPermission("membresia.ver")) return null;
  if (!data) return <Card title="Membresía">Cargando...</Card>;

  return (
    <Card title="Membresía">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span>
          Estado: <Badge color={ESTADO_COLORS[data.estado] ?? "slate"}>{fmtEtiqueta(data.estado)}</Badge>
        </span>
        {data.categoria && (
          <span>Categoría: <Badge color="blue">{fmtEtiqueta(data.categoria)}</Badge></span>
        )}
        {data.porcentaje_asistencia !== null && (
          <span>Asistencia 3 meses: <b>{data.porcentaje_asistencia}%</b></span>
        )}
        <span>Inasistencias consecutivas: <b>{data.inasistencias_consecutivas}</b></span>
        {data.en_proceso_disciplinario && <Badge color="red">Proceso disciplinario</Badge>}
        {data.en_restauracion && <Badge color="amber">En restauración</Badge>}
        {data.fecha_baja && <span>Baja: {fmtFecha(data.fecha_baja)} ({fmtEtiqueta(data.motivo_baja)})</span>}
        {data.inicio_restauracion && <span>Restauración desde: {fmtFecha(data.inicio_restauracion)}</span>}
        {data.fecha_restauracion && <span>Restaurada: {fmtFecha(data.fecha_restauracion)}</span>}
      </div>

      <PermissionGate perm="membresia.editar">
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Button variant="secondary" disabled={accion.isPending} onClick={() => accion.mutate({ tipo: "recalcular" })}>
            Recalcular estado
          </Button>
          {!data.en_restauracion && (
            <Button variant="secondary" disabled={accion.isPending} onClick={() => accion.mutate({ tipo: "restauracion" })}>
              Iniciar restauración
            </Button>
          )}
          {data.en_restauracion && (
            <Button variant="secondary" disabled={accion.isPending} onClick={() => accion.mutate({ tipo: "restauracion/finalizar" })}>
              Finalizar restauración
            </Button>
          )}
          {data.estado === "baja" ? (
            <Button variant="secondary" disabled={accion.isPending} onClick={() => accion.mutate({ tipo: "activar" })}>
              Activar membresía
            </Button>
          ) : (
            <div className="flex items-center gap-2">
              <Select value={motivoBaja} onChange={(e) => setMotivoBaja(e.target.value)} className="w-40">
                <option value="">Motivo de baja...</option>
                {MOTIVOS_BAJA.map((m) => <option key={m} value={m}>{fmtEtiqueta(m)}</option>)}
              </Select>
              <Button
                variant="danger"
                disabled={accion.isPending || !motivoBaja}
                onClick={() => accion.mutate({ tipo: "baja", motivo: motivoBaja })}
              >
                Dar de baja
              </Button>
            </div>
          )}
          <Button variant="secondary" disabled={accion.isPending} onClick={() => descargarArchivo(`/membresia/${personaId}/constancia`, {}, "constancia.pdf", true)}>
            Constancia (PDF)
          </Button>
          <Button variant="secondary" disabled={accion.isPending} onClick={() => descargarArchivo(`/membresia/${personaId}/carta-traslado`, {}, "carta_traslado.pdf", true)}>
            Carta de traslado (PDF)
          </Button>
          <ErrorText>{accion.isError ? "La acción falló" : null}</ErrorText>
        </div>
      </PermissionGate>

      <div className="mt-3">
        <button onClick={() => setVerHistorial(!verHistorial)} className="text-sm text-slate-600 underline">
          {verHistorial ? "Ocultar historial" : "Ver bitácora de estados"}
        </button>
        {verHistorial && (
          <div className="mt-2 max-h-48 overflow-auto">
            <SimpleTable headers={["De", "A", "Fecha"]}>
              {historial.length === 0 ? (
                <EmptyRow colSpan={3} />
              ) : (
                historial.map((h) => (
                  <tr key={h.id}>
                    <td className="px-3 py-1.5">{fmtEtiqueta(h.estado_anterior)}</td>
                    <td className="px-3 py-1.5">{fmtEtiqueta(h.estado_nuevo)}</td>
                    <td className="px-3 py-1.5">{fmtFechaHora(h.fecha)}</td>
                  </tr>
                ))
              )}
            </SimpleTable>
          </div>
        )}
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Cargos
// ---------------------------------------------------------------------------

function CargosCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [tipoCargoId, setTipoCargoId] = useState("");
  const [fechaInicio, setFechaInicio] = useState(hoy());
  const [especifica, setEspecifica] = useState("");
  const [dependencia, setDependencia] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [finalizando, setFinalizando] = useState<string | null>(null);
  const [motivoFin, setMotivoFin] = useState("fin_periodo");

  const { data: tipos = [] } = useQuery({
    queryKey: ["cargos", "tipos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<TipoCargo[]>("/cargos/tipos");
      return data;
    },
    enabled: hasPermission("cargos.ver"),
  });

  const { data: asignaciones = [] } = useQuery({
    queryKey: ["cargos", "persona", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Asignacion[]>(`/cargos/personas/${personaId}`);
      return data;
    },
    enabled: hasPermission("cargos.ver"),
  });

  const asignar = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/cargos", {
        persona_id: personaId,
        tipo_cargo_id: tipoCargoId,
        fecha_inicio: fechaInicio,
        asignacion_especifica: especifica || null,
        dependencia: dependencia || null,
        observaciones: observaciones || null,
      });
    },
    onSuccess: () => {
      setTipoCargoId("");
      setEspecifica("");
      setDependencia("");
      setObservaciones("");
      queryClient.invalidateQueries({ queryKey: ["cargos", "persona", personaId] });
    },
  });

  const finalizar = useMutation({
    mutationFn: async (asignacionId: string) => {
      await axiosInstance.post(`/cargos/${asignacionId}/finalizar`, {
        fecha_fin: hoy(),
        motivo_finalizacion: motivoFin,
      });
    },
    onSuccess: () => {
      setFinalizando(null);
      queryClient.invalidateQueries({ queryKey: ["cargos", "persona", personaId] });
    },
  });

  if (!hasPermission("cargos.ver")) return null;

  return (
    <Card title="Cargos">
      <SimpleTable headers={["Cargo", "Específica", "Dependencia", "Líder", "Desde", "Hasta", "Estado", ""]}>
        {asignaciones.length === 0 ? (
          <EmptyRow colSpan={8} />
        ) : (
          asignaciones.map((a) => (
            <tr key={a.id}>
              <td className="px-3 py-2">
                {a.tipo_cargo_nombre}
                <span className="ml-1 text-xs text-slate-400">({fmtEtiqueta(a.tipo_cargo_tipo)})</span>
              </td>
              <td className="px-3 py-2">{a.asignacion_especifica ?? "-"}</td>
              <td className="px-3 py-2">{a.dependencia ?? "-"}</td>
              <td className="px-3 py-2">{a.lider_nombres ? `${a.lider_nombres} ${a.lider_apellidos ?? ""}` : "-"}</td>
              <td className="px-3 py-2">{fmtFecha(a.fecha_inicio)}</td>
              <td className="px-3 py-2">{a.fecha_fin ? fmtFecha(a.fecha_fin) : "Vigente"}</td>
              <td className="px-3 py-2">
                {a.suspendido ? (
                  <Badge color="amber">Suspendido</Badge>
                ) : a.fecha_fin ? (
                  <Badge>Finalizado ({fmtEtiqueta(a.motivo_finalizacion)})</Badge>
                ) : (
                  <Badge color="green">Activo</Badge>
                )}
              </td>
              <td className="px-3 py-2">
                {!a.fecha_fin && (
                  <PermissionGate perm="cargos.asignar">
                    {finalizando === a.id ? (
                      <div className="flex items-center gap-1">
                        <Select value={motivoFin} onChange={(e) => setMotivoFin(e.target.value)} className="w-32">
                          <option value="fin_periodo">Fin de período</option>
                          <option value="renuncia">Renuncia</option>
                          <option value="fallecimiento">Fallecimiento</option>
                        </Select>
                        <Button variant="secondary" disabled={finalizar.isPending} onClick={() => finalizar.mutate(a.id)}>
                          OK
                        </Button>
                        <Button variant="secondary" onClick={() => setFinalizando(null)}>
                          X
                        </Button>
                      </div>
                    ) : (
                      <Button variant="secondary" onClick={() => setFinalizando(a.id)}>
                        Finalizar
                      </Button>
                    )}
                  </PermissionGate>
                )}
              </td>
            </tr>
          ))
        )}
      </SimpleTable>

      <PermissionGate perm="cargos.asignar">
        <form
          className="mt-3 flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3"
          onSubmit={(e) => {
            e.preventDefault();
            asignar.mutate();
          }}
        >
          <Field label="Cargo">
            <Select required value={tipoCargoId} onChange={(e) => setTipoCargoId(e.target.value)}>
              <option value="">Seleccionar...</option>
              {tipos.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.nombre} ({t.tipo})
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Asignación específica">
            <Input value={especifica} onChange={(e) => setEspecifica(e.target.value)} placeholder="Ej. Comisión de finanzas" />
          </Field>
          <Field label="Dependencia">
            <Input value={dependencia} onChange={(e) => setDependencia(e.target.value)} placeholder="Ej. Diaconía" />
          </Field>
          <Field label="Desde">
            <Input type="date" required value={fechaInicio} onChange={(e) => setFechaInicio(e.target.value)} />
          </Field>
          <Field label="Observaciones">
            <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
          </Field>
          <Button type="submit" disabled={!tipoCargoId || asignar.isPending}>
            Asignar
          </Button>
          <ErrorText>{asignar.isError ? "No se pudo asignar" : null}</ErrorText>
        </form>
      </PermissionGate>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Familia
// ---------------------------------------------------------------------------

function FamiliaCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [familiar, setFamiliar] = useState<{ id: string; nombres: string; apellidos: string } | null>(null);
  const [parentesco, setParentesco] = useState("");

  const { data: vinculos = [], isFetching } = useQuery({
    queryKey: ["familia", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Vinculo[]>(`/personas/${personaId}/familia`);
      return data;
    },
    enabled: hasPermission("personas.ver"),
  });

  const agregar = useMutation({
    mutationFn: async () => {
      await axiosInstance.post(`/personas/${personaId}/familia`, {
        familiar_id: familiar!.id,
        parentesco,
      });
    },
    onSuccess: () => {
      setFamiliar(null);
      setParentesco("");
      queryClient.invalidateQueries({ queryKey: ["familia", personaId] });
    },
  });

  const quitar = useMutation({
    mutationFn: async (vinculoId: string) => {
      await axiosInstance.delete(`/personas/familia/${vinculoId}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["familia", personaId] }),
  });

  if (!hasPermission("personas.ver")) return null;

  return (
    <Card title="Grupo familiar">
      <SimpleTable headers={["Familiar", "Parentesco", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={3}>Cargando...</EmptyRow>
        ) : vinculos.length === 0 ? (
          <EmptyRow colSpan={3} />
        ) : (
          vinculos.map((v) => (
            <tr key={v.id}>
              <td className="px-3 py-2">
                <Link to={`/personas/${v.otro_id}`} className="text-blue-700 hover:underline">
                  {v.familiar_nombres} {v.familiar_apellidos}
                </Link>
              </td>
              <td className="px-3 py-2">
                {v.inverso ? `Es ${v.parentesco} de esta persona` : fmtEtiqueta(v.parentesco)}
              </td>
              <td className="px-3 py-2">
                <PermissionGate perm="personas.editar">
                  <Button variant="danger" disabled={quitar.isPending} onClick={() => quitar.mutate(v.id)}>
                    Quitar
                  </Button>
                </PermissionGate>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>

      <PermissionGate perm="personas.editar">
        <form
          className="mt-3 flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3"
          onSubmit={(e) => {
            e.preventDefault();
            agregar.mutate();
          }}
        >
          <Field label="Familiar">
            <PersonaCombobox onSelect={setFamiliar} placeholder="Buscar..." />
          </Field>
          <Field label="Parentesco">
            <Select required value={parentesco} onChange={(e) => setParentesco(e.target.value)}>
              <option value="">Seleccionar...</option>
              {PARENTESCOS.map((p) => <option key={p} value={p}>{fmtEtiqueta(p)}</option>)}
            </Select>
          </Field>
          <Button type="submit" disabled={!familiar || !parentesco || agregar.isPending}>
            Agregar
          </Button>
          <ErrorText>{agregar.isError ? "No se pudo agregar" : null}</ErrorText>
        </form>
      </PermissionGate>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Asistencia (historial)
// ---------------------------------------------------------------------------

function AsistenciaCard({ personaId }: { personaId: string }) {
  const { hasPermission } = useAuth();
  const { data: registros = [], isFetching } = useQuery({
    queryKey: ["asistencia", "persona", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<RegistroAsistencia[]>(
        "/asistencia/registros",
        { params: { persona_id: personaId, limit: 200 } }
      );
      return data;
    },
    enabled: hasPermission("asistencia.ver"),
  });

  if (!hasPermission("asistencia.ver")) return null;

  return (
    <Card title="Historial de asistencia">
      <SimpleTable headers={["Nº Reg", "Fecha", "Culto", "Observación"]}>
        {isFetching ? (
          <EmptyRow colSpan={4}>Cargando...</EmptyRow>
        ) : registros.length === 0 ? (
          <EmptyRow colSpan={4} />
        ) : (
          registros.map((r) => (
            <tr key={r.id}>
              <td className="px-3 py-2">{r.numero_comprobante}</td>
              <td className="px-3 py-2">{fmtFecha(r.fecha)}</td>
              <td className="px-3 py-2">{r.tipo_culto_nombre}</td>
              <td className="px-3 py-2">{r.observaciones ?? "-"}</td>
            </tr>
          ))
        )}
      </SimpleTable>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Justificaciones
// ---------------------------------------------------------------------------

function JustificacionesCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [fechaNotificacion, setFechaNotificacion] = useState(hoy());
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");
  const [motivo, setMotivo] = useState("");
  const [comentarios, setComentarios] = useState("");

  const { data: justificaciones = [], isFetching } = useQuery({
    queryKey: ["justificaciones", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Justificacion[]>("/justificaciones", {
        params: { persona_id: personaId },
      });
      return data;
    },
    enabled: hasPermission("justificaciones.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/justificaciones", {
        persona_id: personaId,
        fecha_notificacion: fechaNotificacion,
        fecha_desde: fechaDesde,
        fecha_hasta: fechaHasta,
        motivo,
        comentarios: comentarios || null,
      });
    },
    onSuccess: () => {
      setFechaDesde("");
      setFechaHasta("");
      setMotivo("");
      setComentarios("");
      queryClient.invalidateQueries({ queryKey: ["justificaciones", personaId] });
    },
  });

  const eliminar = useMutation({
    mutationFn: async (id: string) => {
      await axiosInstance.delete(`/justificaciones/${id}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["justificaciones", personaId] }),
  });

  if (!hasPermission("justificaciones.ver")) return null;

  return (
    <Card title="Justificación de ausencias">
      <SimpleTable headers={["Notificación", "Cubre", "Motivo", "Comentarios", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : justificaciones.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          justificaciones.map((j) => (
            <tr key={j.id}>
              <td className="px-3 py-2">{fmtFecha(j.fecha_notificacion)}</td>
              <td className="px-3 py-2">{fmtFecha(j.fecha_desde)} → {fmtFecha(j.fecha_hasta)}</td>
              <td className="px-3 py-2">{fmtEtiqueta(j.motivo)}</td>
              <td className="px-3 py-2">{j.comentarios ?? "-"}</td>
              <td className="px-3 py-2">
                <PermissionGate perm="justificaciones.editar">
                  <Button variant="danger" disabled={eliminar.isPending} onClick={() => eliminar.mutate(j.id)}>
                    Eliminar
                  </Button>
                </PermissionGate>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>

      <PermissionGate perm="justificaciones.editar">
        <form
          className="mt-3 flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3"
          onSubmit={(e) => {
            e.preventDefault();
            crear.mutate();
          }}
        >
          <Field label="Notificación">
            <Input type="date" required value={fechaNotificacion} onChange={(e) => setFechaNotificacion(e.target.value)} />
          </Field>
          <Field label="Desde">
            <Input type="date" required value={fechaDesde} onChange={(e) => setFechaDesde(e.target.value)} />
          </Field>
          <Field label="Hasta">
            <Input type="date" required value={fechaHasta} onChange={(e) => setFechaHasta(e.target.value)} />
          </Field>
          <Field label="Motivo">
            <Select required value={motivo} onChange={(e) => setMotivo(e.target.value)}>
              <option value="">Seleccionar...</option>
              {MOTIVOS_JUSTIFICACION.map((m) => <option key={m} value={m}>{fmtEtiqueta(m)}</option>)}
            </Select>
          </Field>
          <Field label="Comentarios">
            <Input value={comentarios} onChange={(e) => setComentarios(e.target.value)} />
          </Field>
          <Button type="submit" disabled={!fechaDesde || !fechaHasta || !motivo || crear.isPending}>
            Registrar
          </Button>
          <ErrorText>{crear.isError ? "No se pudo registrar" : null}</ErrorText>
        </form>
      </PermissionGate>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Beneficios (pag. 4: ayuda económica fija, becas de colegio)
// ---------------------------------------------------------------------------

interface Beneficio {
  id: string;
  categoria: string;
  tipo: string;
  porcentaje: string | null;
  monto_total: string | null;
  beneficiarios: string | null;
  fecha_inicio: string;
  fecha_fin: string | null;
  activo: boolean;
  observaciones: string | null;
}

const TIPOS_BENEFICIO: Record<string, string[]> = {
  ayuda_economica: ["ofrenda_vitalicia", "ofrenda_ancianos", "enfermedad_cronica"],
  colegio: ["beca", "rebaja"],
  otro: ["otro"],
};

function BeneficiosCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [categoria, setCategoria] = useState("ayuda_economica");
  const [tipo, setTipo] = useState("ofrenda_vitalicia");
  const [porcentaje, setPorcentaje] = useState("");
  const [montoTotal, setMontoTotal] = useState("");
  const [beneficiarios, setBeneficiarios] = useState("");
  const [fechaInicio, setFechaInicio] = useState(hoy());
  const [observaciones, setObservaciones] = useState("");

  const { data: beneficios = [], isFetching } = useQuery({
    queryKey: ["beneficios", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Beneficio[]>("/beneficios", {
        params: { persona_id: personaId },
      });
      return data;
    },
    enabled: hasPermission("beneficios.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/beneficios", {
        persona_id: personaId,
        categoria,
        tipo,
        porcentaje: porcentaje || null,
        monto_total: montoTotal || null,
        beneficiarios: beneficiarios || null,
        fecha_inicio: fechaInicio,
        observaciones: observaciones || null,
      });
    },
    onSuccess: () => {
      setPorcentaje("");
      setMontoTotal("");
      setBeneficiarios("");
      setObservaciones("");
      queryClient.invalidateQueries({ queryKey: ["beneficios", personaId] });
    },
  });

  const actualizar = useMutation({
    mutationFn: async ({ id, body }: { id: string; body: Record<string, unknown> }) => {
      await axiosInstance.put(`/beneficios/${id}`, body);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["beneficios", personaId] }),
  });

  if (!hasPermission("beneficios.ver")) return null;

  return (
    <Card title="Beneficios">
      <SimpleTable headers={["Categoría", "Tipo", "Detalle", "Desde", "Hasta", "Estado", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={7}>Cargando...</EmptyRow>
        ) : beneficios.length === 0 ? (
          <EmptyRow colSpan={7} />
        ) : (
          beneficios.map((b) => (
            <tr key={b.id}>
              <td className="px-3 py-2">{fmtEtiqueta(b.categoria)}</td>
              <td className="px-3 py-2">{fmtEtiqueta(b.tipo)}</td>
              <td className="px-3 py-2">
                {b.porcentaje && `${b.porcentaje}% `}
                {b.monto_total && `C$ ${b.monto_total} `}
                {b.beneficiarios && <span className="text-slate-500">({b.beneficiarios})</span>}
              </td>
              <td className="px-3 py-2">{fmtFecha(b.fecha_inicio)}</td>
              <td className="px-3 py-2">{b.fecha_fin ? fmtFecha(b.fecha_fin) : "Vigente"}</td>
              <td className="px-3 py-2">
                {b.activo ? <Badge color="green">Activo</Badge> : <Badge>Inactivo</Badge>}
              </td>
              <td className="px-3 py-2">
                <PermissionGate perm="beneficios.editar">
                  <Button
                    variant="secondary"
                    onClick={() =>
                      actualizar.mutate({
                        id: b.id,
                        body: { activo: !b.activo, fecha_fin: b.activo ? hoy() : null },
                      })
                    }
                  >
                    {b.activo ? "Finalizar" : "Reactivar"}
                  </Button>
                </PermissionGate>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>

      <PermissionGate perm="beneficios.editar">
        <form
          className="mt-3 flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3"
          onSubmit={(e) => {
            e.preventDefault();
            crear.mutate();
          }}
        >
          <Field label="Categoría">
            <Select value={categoria} onChange={(e) => { setCategoria(e.target.value); setTipo(TIPOS_BENEFICIO[e.target.value][0]); }}>
              <option value="ayuda_economica">Ayuda económica</option>
              <option value="colegio">Colegio</option>
              <option value="otro">Otro</option>
            </Select>
          </Field>
          <Field label="Tipo">
            <Select value={tipo} onChange={(e) => setTipo(e.target.value)}>
              {TIPOS_BENEFICIO[categoria].map((t) => <option key={t} value={t}>{fmtEtiqueta(t)}</option>)}
            </Select>
          </Field>
          {categoria === "colegio" && (
            <>
              <Field label="% otorgado">
                <Input type="number" step="0.01" value={porcentaje} onChange={(e) => setPorcentaje(e.target.value)} />
              </Field>
              <Field label="Monto total">
                <Input type="number" step="0.01" value={montoTotal} onChange={(e) => setMontoTotal(e.target.value)} />
              </Field>
              <Field label="Hijos/nietos">
                <Input value={beneficiarios} onChange={(e) => setBeneficiarios(e.target.value)} />
              </Field>
            </>
          )}
          <Field label="Desde">
            <Input type="date" required value={fechaInicio} onChange={(e) => setFechaInicio(e.target.value)} />
          </Field>
          <Field label="Observaciones">
            <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
          </Field>
          <Button type="submit" disabled={crear.isPending}>
            Agregar
          </Button>
          <ErrorText>{crear.isError ? "No se pudo agregar" : null}</ErrorText>
        </form>
      </PermissionGate>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Comprobantes
// ---------------------------------------------------------------------------

function ComprobantesCard({ personaId }: { personaId: string }) {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [tipoCodigo, setTipoCodigo] = useState("");
  const [monto, setMonto] = useState("");
  const [fecha, setFecha] = useState(hoy());
  const [emitido, setEmitido] = useState<number | null>(null);

  const { data: tiposComprobante = [] } = useQuery({
    queryKey: ["catalogos", "tipo_comprobante"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<CatalogoValor[]>("/catalogos/tipo_comprobante");
      return data;
    },
    enabled: hasPermission("catalogos.ver"),
  });

  const { data: comprobantes = [] } = useQuery({
    queryKey: ["comprobantes", "persona", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Comprobante[]>(
        `/comprobantes/personas/${personaId}`
      );
      return data;
    },
    enabled: hasPermission("comprobantes.ver"),
  });

  const emitir = useMutation({
    mutationFn: async () => {
      const { data } = await axiosInstance.post<Comprobante>("/comprobantes", {
        persona_id: personaId,
        tipo_codigo: tipoCodigo,
        monto,
        fecha,
      });
      return data;
    },
    onSuccess: (data) => {
      setEmitido(data.numero_comprobante);
      setMonto("");
      queryClient.invalidateQueries({ queryKey: ["comprobantes", "persona", personaId] });
    },
  });

  if (!hasPermission("comprobantes.ver")) return null;

  return (
    <Card title="Comprobantes">
      <PermissionGate perm="comprobantes.emitir">
        <form
          className="mb-3 flex max-w-2xl flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            emitir.mutate();
          }}
        >
          <Field label="Tipo">
            {tiposComprobante.length > 0 ? (
              <Select required value={tipoCodigo} onChange={(e) => setTipoCodigo(e.target.value)}>
                <option value="">Seleccionar...</option>
                {tiposComprobante.map((t) => (
                  <option key={t.id} value={t.codigo}>{t.etiqueta}</option>
                ))}
              </Select>
            ) : (
              <Input required value={tipoCodigo} onChange={(e) => setTipoCodigo(e.target.value)} placeholder="diezmo, ofrenda..." />
            )}
          </Field>
          <Field label="Monto">
            <Input required type="number" step="0.01" min="0" value={monto} onChange={(e) => setMonto(e.target.value)} />
          </Field>
          <Field label="Fecha">
            <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
          </Field>
          <Button type="submit" disabled={emitir.isPending}>
            Emitir
          </Button>
        </form>
        {emitido !== null && (
          <p className="mb-3 text-sm text-green-700">
            Comprobante Nº <b>{emitido}</b> emitido.
          </p>
        )}
        <ErrorText>{emitir.isError ? "No se pudo emitir el comprobante" : null}</ErrorText>
      </PermissionGate>

      <SimpleTable headers={["Nº", "Tipo", "Monto", "Fecha"]}>
        {comprobantes.length === 0 ? (
          <EmptyRow colSpan={4} />
        ) : (
          comprobantes.map((c) => (
            <tr key={c.id}>
              <td className="px-3 py-2">{c.numero_comprobante}</td>
              <td className="px-3 py-2">{fmtEtiqueta(c.tipo_codigo)}</td>
              <td className="px-3 py-2">{c.monto}</td>
              <td className="px-3 py-2">{fmtFecha(c.fecha)}</td>
            </tr>
          ))
        )}
      </SimpleTable>
    </Card>
  );
}

// ---------------------------------------------------------------------------
// Página
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Foto del perfil
// ---------------------------------------------------------------------------

function FotoAvatar({ persona }: { persona: Persona }) {
  const queryClient = useQueryClient();
  const inputRef = useRef<HTMLInputElement>(null);

  const { data: fotoUrl } = useQuery({
    queryKey: ["persona-foto", persona.id, persona.foto_path],
    queryFn: async () => {
      try {
        const { data } = await axiosInstance.get(`/personas/${persona.id}/foto`, {
          responseType: "blob",
        });
        return URL.createObjectURL(data as Blob);
      } catch {
        return null;
      }
    },
    enabled: Boolean(persona.foto_path),
    staleTime: Infinity,
  });

  const subir = useMutation({
    mutationFn: async (archivo: File) => {
      const form = new FormData();
      form.append("archivo", archivo);
      await axiosInstance.post(`/personas/${persona.id}/foto`, form);
    },
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["personas", "detalle", persona.id] }),
  });

  return (
    <div className="flex items-center gap-2">
      {fotoUrl ? (
        <img
          src={fotoUrl}
          alt={`${persona.nombres} ${persona.apellidos}`}
          className="h-14 w-14 rounded-full border border-slate-200 object-cover"
        />
      ) : (
        <div className="flex h-14 w-14 items-center justify-center rounded-full bg-slate-100 text-lg font-semibold text-slate-400">
          {persona.nombres.charAt(0)}{persona.apellidos.charAt(0)}
        </div>
      )}
      <PermissionGate perm="personas.editar">
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) subir.mutate(f);
            e.target.value = "";
          }}
        />
        <Button variant="secondary" disabled={subir.isPending} onClick={() => inputRef.current?.click()}>
          {subir.isPending ? "Subiendo..." : fotoUrl ? "Cambiar foto" : "Subir foto"}
        </Button>
      </PermissionGate>
    </div>
  );
}

export function PersonaDetallePage() {
  const { personaId } = useParams<{ personaId: string }>();
  const queryClient = useQueryClient();
  const { data: persona, isLoading, isError } = useQuery({
    queryKey: ["personas", "detalle", personaId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Persona>(`/personas/${personaId}`);
      return data;
    },
  });

  const { data: campos = [] } = useQuery({
    queryKey: ["campos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Campo[]>("/campos");
      return data;
    },
  });

  const convertirMiembro = useMutation({
    mutationFn: async () => {
      await axiosInstance.put(`/personas/${personaId}`, { es_miembro: true });
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["personas", "detalle", personaId] }),
  });

  if (isLoading) return <p className="text-sm text-slate-500">Cargando...</p>;
  if (isError || !persona)
    return <p className="text-sm text-red-600">Persona no encontrada.</p>;

  return (
    <div className="space-y-4">
      <PageHeader title={`${persona.nombres} ${persona.apellidos}`}>
        <Link to="/personas" className="text-sm text-slate-600 hover:underline">
          ← Volver a personas
        </Link>
      </PageHeader>

      <div className="flex flex-wrap items-center gap-3 text-sm text-slate-600">
        <FotoAvatar persona={persona} />
        {persona.es_miembro ? <Badge color="blue">Miembro</Badge> : <Badge>Visita</Badge>}
        {persona.codigo_miembro !== null && (
          <Badge color="green">Código #{persona.codigo_miembro}</Badge>
        )}
        {persona.categoria && <Badge color="amber">{fmtEtiqueta(persona.categoria)}</Badge>}
        {persona.edad !== null && <span>Edad: {persona.edad}</span>}
        {persona.campo_id && <span>Campo: {campoPersona(persona.campo_id, campos)}</span>}
        {!persona.es_miembro && (
          <PermissionGate perm="personas.editar">
            <Button
              variant="secondary"
              disabled={convertirMiembro.isPending}
              onClick={() => convertirMiembro.mutate()}
            >
              Convertir en miembro
            </Button>
          </PermissionGate>
        )}
      </div>

      <DatosPersonalesCard persona={persona} campos={campos} />
      <MembresiaCard personaId={persona.id} />
      <FamiliaCard personaId={persona.id} />
      <CargosCard personaId={persona.id} />
      <AsistenciaCard personaId={persona.id} />
      <JustificacionesCard personaId={persona.id} />
      <BeneficiosCard personaId={persona.id} />
      <ComprobantesCard personaId={persona.id} />
    </div>
  );
}
