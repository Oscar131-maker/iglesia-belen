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
import { fmtEtiqueta, fmtFecha } from "@/lib/download";

interface Persona {
  id: string;
  nombres: string;
  apellidos: string;
}

interface Registro {
  id: string;
  tipo: string;
  fecha: string;
  persona_id: string | null;
  persona2_id: string | null;
  persona_nombre: string | null;
  persona2_nombre: string | null;
  detalle: Record<string, string>;
  observaciones: string | null;
}

const TIPOS: { value: string; label: string }[] = [
  { value: "bautismo", label: "Bautismo" },
  { value: "matrimonio", label: "Matrimonio" },
  { value: "presentacion_nino", label: "Presentación de niños" },
  { value: "aceptacion", label: "Aceptación / Reconciliación" },
  { value: "noviazgo", label: "Noviazgo" },
  { value: "quinceanos", label: "Quinceaños" },
  { value: "otro", label: "Otro" },
];

const LABEL_TIPO = Object.fromEntries(TIPOS.map((t) => [t.value, t.label]));

// Campos de `detalle` requeridos por cada tipo (pag. 9 del documento).
const CAMPOS_DETALLE: Record<string, { campo: string; label: string; tipo?: string }[]> = {
  bautismo: [],
  matrimonio: [],
  presentacion_nino: [
    { campo: "nombre_nino", label: "Nombre del niño/a" },
    { campo: "nombres_padres", label: "Nombres de los padres" },
    { campo: "fecha_nacimiento_nino", label: "Fecha de nacimiento", tipo: "date" },
  ],
  aceptacion: [
    { campo: "tipo_aceptacion", label: "Tipo (Aceptación/Reconciliación)" },
    { campo: "invitado_por", label: "Invitado por" },
    { campo: "culto", label: "Culto" },
    { campo: "nombre_consejero", label: "Nombre del consejero" },
  ],
  noviazgo: [],
  quinceanos: [{ campo: "nombres_padres", label: "Nombres de los padres" }],
  otro: [{ campo: "descripcion", label: "Descripción" }],
};

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

export function RegistrosPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [tipoFiltro, setTipoFiltro] = useState("");
  const [mostrarForm, setMostrarForm] = useState(false);

  // Formulario
  const [tipo, setTipo] = useState("bautismo");
  const [fecha, setFecha] = useState(hoy());
  const [persona, setPersona] = useState<Persona | null>(null);
  const [persona2, setPersona2] = useState<Persona | null>(null);
  const [detalle, setDetalle] = useState<Record<string, string>>({});
  const [observaciones, setObservaciones] = useState("");

  const { data: registros = [], isFetching } = useQuery({
    queryKey: ["registros-varios", tipoFiltro],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Registro[]>("/registros-varios", {
        params: { tipo: tipoFiltro || undefined },
      });
      return data;
    },
    enabled: hasPermission("registros.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/registros-varios", {
        tipo,
        fecha,
        persona_id: persona?.id ?? null,
        persona2_id: persona2?.id ?? null,
        detalle,
        observaciones: observaciones || null,
      });
    },
    onSuccess: () => {
      setPersona(null);
      setPersona2(null);
      setDetalle({});
      setObservaciones("");
      setMostrarForm(false);
      queryClient.invalidateQueries({ queryKey: ["registros-varios"] });
    },
  });

  const eliminar = useMutation({
    mutationFn: async (id: string) => {
      await axiosInstance.delete(`/registros-varios/${id}`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["registros-varios"] }),
  });

  const doblePersona = tipo === "matrimonio" || tipo === "noviazgo";
  const camposDetalle = CAMPOS_DETALLE[tipo] ?? [];

  return (
    <div className="space-y-4">
      <PageHeader title="Registros varios">
        <PermissionGate perm="registros.editar">
          <Button variant="secondary" onClick={() => setMostrarForm(!mostrarForm)}>
            {mostrarForm ? "Ocultar formulario" : "Nuevo registro"}
          </Button>
        </PermissionGate>
      </PageHeader>

      {mostrarForm && (
        <PermissionGate perm="registros.editar">
          <Card title="Nuevo registro">
            <form
              className="space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                crear.mutate();
              }}
            >
              <div className="flex max-w-2xl flex-wrap items-end gap-3">
                <Field label="Tipo">
                  <Select
                    value={tipo}
                    onChange={(e) => {
                      setTipo(e.target.value);
                      setDetalle({});
                    }}
                  >
                    {TIPOS.map((t) => (
                      <option key={t.value} value={t.value}>{t.label}</option>
                    ))}
                  </Select>
                </Field>
                <Field label="Fecha">
                  <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
                </Field>
              </div>

              <div className="flex max-w-3xl flex-wrap gap-4">
                <Field label={doblePersona ? "Primer hermano/a" : tipo === "quinceanos" ? "Quinceañera" : "Persona"}>
                  <PersonaCombobox onSelect={setPersona} placeholder="Buscar..." />
                </Field>
                {doblePersona && (
                  <Field label="Segundo hermano/a">
                    <PersonaCombobox onSelect={setPersona2} placeholder="Buscar..." />
                  </Field>
                )}
              </div>
              {persona && <p className="text-sm">→ {persona.nombres} {persona.apellidos}</p>}
              {persona2 && <p className="text-sm">→ {persona2.nombres} {persona2.apellidos}</p>}

              {camposDetalle.length > 0 && (
                <div className="flex max-w-3xl flex-wrap items-end gap-3">
                  {camposDetalle.map((c) => (
                    <Field key={c.campo} label={c.label}>
                      <Input
                        type={c.tipo ?? "text"}
                        value={detalle[c.campo] ?? ""}
                        onChange={(e) => setDetalle((d) => ({ ...d, [c.campo]: e.target.value }))}
                      />
                    </Field>
                  ))}
                </div>
              )}

              <div className="flex max-w-2xl items-end gap-3">
                <Field label="Observaciones">
                  <Input value={observaciones} onChange={(e) => setObservaciones(e.target.value)} />
                </Field>
                <Button type="submit" disabled={crear.isPending}>
                  Guardar
                </Button>
                <ErrorText>{crear.isError ? "No se pudo guardar" : null}</ErrorText>
              </div>
            </form>
          </Card>
        </PermissionGate>
      )}

      <div className="flex items-center gap-3">
        <Select value={tipoFiltro} onChange={(e) => setTipoFiltro(e.target.value)} className="w-56">
          <option value="">Todos los tipos</option>
          {TIPOS.map((t) => (
            <option key={t.value} value={t.value}>{t.label}</option>
          ))}
        </Select>
      </div>

      <SimpleTable headers={["Fecha", "Tipo", "Detalle", "Observaciones", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : registros.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          registros.map((r) => (
            <tr key={r.id}>
              <td className="px-3 py-2">{fmtFecha(r.fecha)}</td>
              <td className="px-3 py-2"><Badge color="blue">{LABEL_TIPO[r.tipo] ?? r.tipo}</Badge></td>
              <td className="px-3 py-2">
                {r.persona_id ? (
                  <Link to={`/personas/${r.persona_id}`} className="text-blue-700 hover:underline">
                    {r.persona_nombre}
                  </Link>
                ) : null}
                {r.persona2_id && (
                  <>
                    {" y "}
                    <Link to={`/personas/${r.persona2_id}`} className="text-blue-700 hover:underline">
                      {r.persona2_nombre}
                    </Link>
                  </>
                )}
                {(() => {
                  const otros = Object.entries(r.detalle).filter(([, v]) => v);
                  return otros.length > 0 ? (
                    <span className="block text-xs text-slate-500">
                      {otros.map(([k, v]) => `${fmtEtiqueta(k)}: ${fmtEtiqueta(v)}`).join(" · ")}
                    </span>
                  ) : null;
                })()}
              </td>
              <td className="px-3 py-2">{r.observaciones ?? "-"}</td>
              <td className="px-3 py-2">
                <PermissionGate perm="registros.editar">
                  <Button variant="danger" disabled={eliminar.isPending} onClick={() => eliminar.mutate(r.id)}>
                    Eliminar
                  </Button>
                </PermissionGate>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}
