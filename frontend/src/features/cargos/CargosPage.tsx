import { useState } from "react";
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

interface TipoCargo {
  id: string;
  nombre: string;
  tipo: string;
  activo: boolean;
}

interface Asignacion {
  id: string;
  persona_id: string;
  tipo_cargo_id: string;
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

interface Persona {
  id: string;
  nombres: string;
  apellidos: string;
}

const TIPOS = [
  "pastoral",
  "diaconia",
  "comisiones",
  "sociedades",
  "maestros",
  "ministerios",
  "equipo_apoyo",
  "personal_contratado",
  "comisiones_especiales",
  "otro",
];

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function TiposCard() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [nombre, setNombre] = useState("");
  const [tipo, setTipo] = useState("otro");

  const { data: tipos = [] } = useQuery({
    queryKey: ["cargos", "tipos", "todos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<TipoCargo[]>("/cargos/tipos", {
        params: { solo_activos: false },
      });
      return data;
    },
    enabled: hasPermission("cargos.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/cargos/tipos", { nombre, tipo });
    },
    onSuccess: () => {
      setNombre("");
      queryClient.invalidateQueries({ queryKey: ["cargos", "tipos"] });
    },
  });

  const actualizar = useMutation({
    mutationFn: async ({ id, cambios }: { id: string; cambios: Partial<TipoCargo> }) => {
      await axiosInstance.put(`/cargos/tipos/${id}`, cambios);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["cargos", "tipos"] }),
  });

  const grupos = tipos.reduce<Record<string, TipoCargo[]>>((acc, t) => {
    (acc[t.tipo] ??= []).push(t);
    return acc;
  }, {});

  return (
    <Card title="Tipos de cargo">
      <PermissionGate perm="cargos.administrar">
        <form
          className="mb-3 flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            crear.mutate();
          }}
        >
          <Field label="Nombre">
            <Input required value={nombre} onChange={(e) => setNombre(e.target.value)} />
          </Field>
          <Field label="Tipo">
            <Select value={tipo} onChange={(e) => setTipo(e.target.value)}>
              {TIPOS.map((t) => (
                <option key={t} value={t}>{fmtEtiqueta(t)}</option>
              ))}
            </Select>
          </Field>
          <Button type="submit" disabled={crear.isPending}>
            Crear tipo
          </Button>
          <ErrorText>{crear.isError ? "No se pudo crear" : null}</ErrorText>
        </form>
      </PermissionGate>

      {Object.keys(grupos).length === 0 ? (
        <span className="text-sm text-slate-400">Sin tipos definidos</span>
      ) : (
        <div className="space-y-2">
          {Object.entries(grupos).map(([grupo, items]) => (
            <div key={grupo}>
              <p className="text-xs font-semibold uppercase text-slate-500">{fmtEtiqueta(grupo)}</p>
              <div className="mt-1 flex flex-wrap gap-2">
                {items.map((t) => (
                  <span key={t.id} className="flex items-center gap-1">
                    <Badge color={t.activo ? "blue" : "slate"}>
                      {t.nombre}
                      {!t.activo && " (inactivo)"}
                    </Badge>
                    <PermissionGate perm="cargos.administrar">
                      <button
                        className="text-xs text-slate-400 hover:text-slate-700"
                        onClick={() => actualizar.mutate({ id: t.id, cambios: { activo: !t.activo } })}
                      >
                        {t.activo ? "desact." : "activar"}
                      </button>
                    </PermissionGate>
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

export function CargosPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [persona, setPersona] = useState<Persona | null>(null);
  const [tipoCargoId, setTipoCargoId] = useState("");
  const [fechaInicio, setFechaInicio] = useState(hoy());
  const [especifica, setEspecifica] = useState("");
  const [dependencia, setDependencia] = useState("");
  const [motivoFin, setMotivoFin] = useState("fin_periodo");

  const { data: tipos = [] } = useQuery({
    queryKey: ["cargos", "tipos", "todos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<TipoCargo[]>("/cargos/tipos", {
        params: { solo_activos: false },
      });
      return data;
    },
    enabled: hasPermission("cargos.ver"),
  });

  const { data: asignaciones = [], isFetching } = useQuery({
    queryKey: ["cargos", "persona", persona?.id],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Asignacion[]>(
        `/cargos/personas/${persona!.id}`
      );
      return data;
    },
    enabled: hasPermission("cargos.ver") && Boolean(persona),
  });

  const asignar = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/cargos", {
        persona_id: persona!.id,
        tipo_cargo_id: tipoCargoId,
        fecha_inicio: fechaInicio,
        asignacion_especifica: especifica || null,
        dependencia: dependencia || null,
      });
    },
    onSuccess: () => {
      setTipoCargoId("");
      setEspecifica("");
      setDependencia("");
      queryClient.invalidateQueries({ queryKey: ["cargos", "persona", persona?.id] });
    },
  });

  const finalizar = useMutation({
    mutationFn: async (asignacionId: string) => {
      await axiosInstance.post(`/cargos/${asignacionId}/finalizar`, {
        fecha_fin: hoy(),
        motivo_finalizacion: motivoFin,
      });
    },
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["cargos", "persona", persona?.id] }),
  });

  const tiposActivos = tipos.filter((t) => t.activo);

  return (
    <div className="space-y-4">
      <PageHeader title="Cargos" />

      <TiposCard />

      <Card title="Cargos por persona">
        <div className="max-w-xl space-y-3">
          <PersonaCombobox onSelect={setPersona} placeholder="Buscar persona..." />
          {persona && (
            <>
              <p className="text-sm">
                <b>{persona.nombres} {persona.apellidos}</b>
              </p>
              <SimpleTable headers={["Cargo", "Específica", "Dependencia", "Desde", "Hasta", "Estado", ""]}>
                {isFetching ? (
                  <EmptyRow colSpan={7}>Cargando...</EmptyRow>
                ) : asignaciones.length === 0 ? (
                  <EmptyRow colSpan={7} />
                ) : (
                  asignaciones.map((a) => (
                    <tr key={a.id}>
                      <td className="px-3 py-2">
                        {a.tipo_cargo_nombre}
                        <span className="ml-1 text-xs text-slate-400">({a.tipo_cargo_tipo})</span>
                      </td>
                      <td className="px-3 py-2">{a.asignacion_especifica ?? "-"}</td>
                      <td className="px-3 py-2">{a.dependencia ?? "-"}</td>
                      <td className="px-3 py-2">{fmtFecha(a.fecha_inicio)}</td>
                      <td className="px-3 py-2">{a.fecha_fin ? fmtFecha(a.fecha_fin) : "Vigente"}</td>
                      <td className="px-3 py-2">
                        {a.suspendido ? (
                          <Badge color="amber">Suspendido</Badge>
                        ) : a.fecha_fin ? (
                          <Badge>Finalizado</Badge>
                        ) : (
                          <Badge color="green">Activo</Badge>
                        )}
                      </td>
                      <td className="px-3 py-2">
                        {!a.fecha_fin && (
                          <PermissionGate perm="cargos.asignar">
                            <div className="flex items-center gap-1">
                              <Select value={motivoFin} onChange={(e) => setMotivoFin(e.target.value)} className="w-32">
                                <option value="fin_periodo">Fin período</option>
                                <option value="renuncia">Renuncia</option>
                                <option value="fallecimiento">Fallecimiento</option>
                              </Select>
                              <Button
                                variant="secondary"
                                disabled={finalizar.isPending}
                                onClick={() => finalizar.mutate(a.id)}
                              >
                                Finalizar
                              </Button>
                            </div>
                          </PermissionGate>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </SimpleTable>

              <PermissionGate perm="cargos.asignar">
                <form
                  className="flex flex-wrap items-end gap-3 border-t border-slate-100 pt-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    asignar.mutate();
                  }}
                >
                  <Field label="Cargo">
                    <Select
                      required
                      value={tipoCargoId}
                      onChange={(e) => setTipoCargoId(e.target.value)}
                    >
                      <option value="">Seleccionar...</option>
                      {tiposActivos.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.nombre} ({t.tipo})
                        </option>
                      ))}
                    </Select>
                  </Field>
                  <Field label="Asignación específica">
                    <Input value={especifica} onChange={(e) => setEspecifica(e.target.value)} />
                  </Field>
                  <Field label="Dependencia">
                    <Input value={dependencia} onChange={(e) => setDependencia(e.target.value)} />
                  </Field>
                  <Field label="Desde">
                    <Input
                      type="date"
                      required
                      value={fechaInicio}
                      onChange={(e) => setFechaInicio(e.target.value)}
                    />
                  </Field>
                  <Button type="submit" disabled={!tipoCargoId || asignar.isPending}>
                    Asignar cargo
                  </Button>
                  <ErrorText>{asignar.isError ? "No se pudo asignar" : null}</ErrorText>
                </form>
              </PermissionGate>
            </>
          )}
        </div>
      </Card>
    </div>
  );
}
