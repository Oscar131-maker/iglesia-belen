import { Fragment, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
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
  SimpleTable,
} from "@/components/ui";
import { fmtEtiqueta, fmtFecha, fmtFechaHora } from "@/lib/download";

interface Elegible {
  persona_id: string;
  nombres: string;
  apellidos: string;
}

interface EvaluacionFila {
  persona_id: string;
  nombres: string;
  apellidos: string;
  edad: number | null;
  categoria: string | null;
  tiene_voz_voto: boolean;
  motivo: string;
  cultos_requeridos: number;
  cultos_cumplidos: number;
  sesiones_asistidas: number;
}

interface Evaluacion {
  evaluacion: EvaluacionFila[];
  total: number;
  total_evaluados: number;
  mes_evaluado: string;
}

interface Sesion {
  id: string;
  fecha: string;
  descripcion: string;
  cerrada: boolean;
  resultado: { elegibles: Elegible[]; total: number } | null;
  creado_en: string;
  cerrada_en: string | null;
}

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function EvaluacionSesion({ sesionId }: { sesionId: string }) {
  const [filtro, setFiltro] = useState<"todos" | "tiene" | "no_tiene">("todos");
  const [verImprimible, setVerImprimible] = useState(false);

  const { data, isFetching } = useQuery({
    queryKey: ["voz-voto", "evaluacion", sesionId],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Evaluacion>(`/sesiones/${sesionId}/evaluacion`);
      return data;
    },
  });

  if (isFetching || !data) return <p className="text-sm text-slate-500">Evaluando...</p>;

  const filas = data.evaluacion.filter((e) =>
    filtro === "todos" ? true : filtro === "tiene" ? e.tiene_voz_voto : !e.tiene_voz_voto
  );
  const elegibles = data.evaluacion.filter((e) => e.tiene_voz_voto);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <span>
          Mes evaluado: <b>{data.mes_evaluado}</b>
        </span>
        <span>
          <Badge color="green">{data.total} con voz y voto</Badge>{" "}
          <Badge color="red">{data.total_evaluados - data.total} sin voz y voto</Badge>
        </span>
        <div className="flex gap-1">
          {(["todos", "tiene", "no_tiene"] as const).map((f) => (
            <Button
              key={f}
              variant="secondary"
              onClick={() => setFiltro(f)}
              className={filtro === f ? "bg-slate-800 text-white" : ""}
            >
              {f === "todos" ? "Todos" : f === "tiene" ? "Tiene" : "No tiene"}
            </Button>
          ))}
        </div>
        <Button variant="secondary" onClick={() => setVerImprimible(!verImprimible)}>
          {verImprimible ? "Ocultar lista" : "Lista para mural"}
        </Button>
      </div>

      {verImprimible && (
        <div className="rounded border border-slate-300 bg-white p-6 text-sm">
          <p className="text-center font-semibold">SESIÓN DE NEGOCIOS — HERMANOS CON VOZ Y VOTO</p>
          <ol className="mt-4 columns-2 gap-8 [column-fill:balance]">
            {elegibles.map((e, i) => (
              <li key={e.persona_id} className="mb-1 flex gap-2">
                <span className="w-8 text-right tabular-nums">{i + 1}.</span>
                <span>{e.nombres} {e.apellidos}</span>
              </li>
            ))}
          </ol>
          <p className="mt-4 text-center text-xs text-slate-500">
            Imprima esta sección desde el navegador (Ctrl+P).
          </p>
        </div>
      )}

      <SimpleTable
        headers={["Nº", "Hermano", "Categoría", "Voz y voto", "Motivo", "Cultos", "Sesiones"]}
      >
        {filas.length === 0 ? (
          <EmptyRow colSpan={7} />
        ) : (
          filas.map((e, i) => (
            <tr key={e.persona_id}>
              <td className="px-3 py-2 text-slate-400">{i + 1}</td>
              <td className="px-3 py-2">
                {e.apellidos}, {e.nombres}
              </td>
              <td className="px-3 py-2">{fmtEtiqueta(e.categoria)}</td>
              <td className="px-3 py-2">
                {e.tiene_voz_voto ? (
                  <Badge color="green">TIENE</Badge>
                ) : (
                  <Badge color="red">NO TIENE</Badge>
                )}
              </td>
              <td className="px-3 py-2 text-slate-600">{e.motivo || "-"}</td>
              <td className="px-3 py-2">
                {e.cultos_cumplidos}/{e.cultos_requeridos}
              </td>
              <td className="px-3 py-2">{e.sesiones_asistidas}/3</td>
            </tr>
          ))
        )}
      </SimpleTable>
    </div>
  );
}

export function VozVotoPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [fecha, setFecha] = useState(hoy());
  const [descripcion, setDescripcion] = useState("");
  const [expandida, setExpandida] = useState<string | null>(null);

  const { data: sesiones = [], isFetching } = useQuery({
    queryKey: ["voz-voto", "sesiones"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Sesion[]>("/sesiones");
      return data;
    },
    enabled: hasPermission("voz_voto.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/sesiones", { fecha, descripcion });
    },
    onSuccess: () => {
      setDescripcion("");
      queryClient.invalidateQueries({ queryKey: ["voz-voto", "sesiones"] });
    },
  });

  const cerrar = useMutation({
    mutationFn: async (sesionId: string) => {
      await axiosInstance.post(`/sesiones/${sesionId}/cerrar`);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["voz-voto", "sesiones"] }),
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Voz y Voto" />

      <PermissionGate perm="voz_voto.administrar">
        <Card title="Nueva sesión">
          <form
            className="flex max-w-2xl flex-wrap items-end gap-3"
            onSubmit={(e) => {
              e.preventDefault();
              crear.mutate();
            }}
          >
            <Field label="Fecha">
              <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
            </Field>
            <Field label="Descripción">
              <Input
                required
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
                placeholder="Asamblea ordinaria..."
              />
            </Field>
            <Button type="submit" disabled={crear.isPending}>
              Crear sesión
            </Button>
            <ErrorText>{crear.isError ? "No se pudo crear la sesión" : null}</ErrorText>
          </form>
        </Card>
      </PermissionGate>

      <SimpleTable headers={["Fecha", "Descripción", "Estado", "Elegibles", "Cerrada", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={6}>Cargando...</EmptyRow>
        ) : sesiones.length === 0 ? (
          <EmptyRow colSpan={6} />
        ) : (
          sesiones.map((s) => (
            <Fragment key={s.id}>
              <tr>
                <td className="px-3 py-2">{fmtFecha(s.fecha)}</td>
                <td className="px-3 py-2">{s.descripcion}</td>
                <td className="px-3 py-2">
                  {s.cerrada ? <Badge color="slate">Cerrada</Badge> : <Badge color="green">Abierta</Badge>}
                </td>
                <td className="px-3 py-2">{s.resultado ? s.resultado.total : "-"}</td>
                <td className="px-3 py-2">{fmtFechaHora(s.cerrada_en)}</td>
                <td className="px-3 py-2">
                  <div className="flex gap-2">
                    <Button
                      variant="secondary"
                      onClick={() => setExpandida(expandida === s.id ? null : s.id)}
                    >
                      {expandida === s.id ? "Ocultar" : "Ver evaluación"}
                    </Button>
                    {!s.cerrada && (
                      <PermissionGate perm="voz_voto.administrar">
                        <Button
                          variant="danger"
                          disabled={cerrar.isPending}
                          onClick={() => {
                            if (
                              window.confirm(
                                "¿Cerrar la sesión? El resultado quedará congelado de forma inmutable."
                              )
                            ) {
                              cerrar.mutate(s.id);
                            }
                          }}
                        >
                          Cerrar sesión
                        </Button>
                      </PermissionGate>
                    )}
                  </div>
                </td>
              </tr>
              {expandida === s.id && (
                <tr>
                  <td colSpan={6} className="bg-slate-50 px-3 py-2">
                    <EvaluacionSesion sesionId={s.id} />
                  </td>
                </tr>
              )}
            </Fragment>
          ))
        )}
      </SimpleTable>
    </div>
  );
}
