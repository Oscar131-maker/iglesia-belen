import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { PermissionGate } from "@/components/PermissionGate";
import { useAuth } from "@/features/auth/useAuth";
import {
  Button,
  Card,
  EmptyRow,
  ErrorText,
  Field,
  PageHeader,
  SimpleTable,
} from "@/components/ui";
import { fmtFechaHora } from "@/lib/download";

interface Parametro {
  clave: string;
  valor: unknown;
  descripcion: string;
  actualizado_en: string;
}

export function ParametrosPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [editando, setEditando] = useState<string | null>(null);
  const [valorTexto, setValorTexto] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [errorJson, setErrorJson] = useState(false);

  const { data: parametros = [], isFetching } = useQuery({
    queryKey: ["parametros"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Parametro[]>("/parametros");
      return data;
    },
    enabled: hasPermission("parametros.ver"),
  });

  const guardar = useMutation({
    mutationFn: async ({ clave, valor }: { clave: string; valor: unknown }) => {
      await axiosInstance.put(`/parametros/${clave}`, {
        valor,
        descripcion: descripcion || undefined,
      });
    },
    onSuccess: () => {
      setEditando(null);
      queryClient.invalidateQueries({ queryKey: ["parametros"] });
    },
  });

  function iniciarEdicion(p: Parametro) {
    setEditando(p.clave);
    setValorTexto(JSON.stringify(p.valor, null, 2));
    setDescripcion(p.descripcion);
    setErrorJson(false);
  }

  function confirmar(clave: string) {
    try {
      const valor = JSON.parse(valorTexto);
      setErrorJson(false);
      guardar.mutate({ clave, valor });
    } catch {
      setErrorJson(true);
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Parámetros del sistema" />
      <p className="text-sm text-slate-500">
        Los valores se editan como JSON (ej. <code>{"{\"cantidad\": 3}"}</code>).
      </p>

      <SimpleTable headers={["Clave", "Valor", "Descripción", "Actualizado", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : parametros.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          parametros.map((p) => (
            <tr key={p.clave}>
              <td className="px-3 py-2 font-mono text-xs">{p.clave}</td>
              <td className="px-3 py-2">
                <code className="text-xs">{JSON.stringify(p.valor)}</code>
              </td>
              <td className="px-3 py-2 text-slate-600">{p.descripcion || "-"}</td>
              <td className="px-3 py-2">{fmtFechaHora(p.actualizado_en)}</td>
              <td className="px-3 py-2">
                <PermissionGate perm="parametros.editar">
                  <Button variant="secondary" onClick={() => iniciarEdicion(p)}>
                    Editar
                  </Button>
                </PermissionGate>
              </td>
            </tr>
          ))
        )}
      </SimpleTable>

      {editando && (
        <Card title={`Editar "${editando}"`}>
          <div className="max-w-xl space-y-3">
            <Field label="Valor (JSON)">
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 font-mono text-sm"
                rows={4}
                value={valorTexto}
                onChange={(e) => setValorTexto(e.target.value)}
              />
            </Field>
            <Field label="Descripción (opcional)">
              <textarea
                className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                rows={2}
                value={descripcion}
                onChange={(e) => setDescripcion(e.target.value)}
              />
            </Field>
            {errorJson && <ErrorText>El valor no es JSON válido.</ErrorText>}
            <ErrorText>
              {guardar.isError ? "El servidor rechazó el valor (revise el esquema de la clave)." : null}
            </ErrorText>
            <div className="flex gap-2">
              <Button disabled={guardar.isPending} onClick={() => confirmar(editando)}>
                {guardar.isPending ? "Guardando..." : "Guardar"}
              </Button>
              <Button variant="secondary" onClick={() => setEditando(null)}>
                Cancelar
              </Button>
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
