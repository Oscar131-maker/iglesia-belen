import { useState } from "react";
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

interface CatalogoValor {
  id: string;
  tipo: string;
  codigo: string;
  etiqueta: string;
  orden: number;
  activo: boolean;
  padre_id: string | null;
}

const TIPOS_SUGERIDOS = [
  "tipo_comprobante",
  "motivo_baja",
  "motivo_justificacion",
  "forma_ingreso",
  "estado_civil",
  "parentesco",
  "don_espiritual",
  "sociedad",
  "municipio",
  "departamento",
];

export function CatalogosPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [tipo, setTipo] = useState("tipo_comprobante");
  const [codigo, setCodigo] = useState("");
  const [etiqueta, setEtiqueta] = useState("");
  const [orden, setOrden] = useState("0");

  const { data: valores = [], isFetching } = useQuery({
    queryKey: ["catalogos", tipo],
    queryFn: async () => {
      const { data } = await axiosInstance.get<CatalogoValor[]>(`/catalogos/${tipo}`, {
        params: { solo_activos: false },
      });
      return data;
    },
    enabled: hasPermission("catalogos.ver") && Boolean(tipo),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/catalogos", {
        tipo,
        codigo,
        etiqueta,
        orden: Number(orden) || 0,
      });
    },
    onSuccess: () => {
      setCodigo("");
      setEtiqueta("");
      setOrden("0");
      queryClient.invalidateQueries({ queryKey: ["catalogos", tipo] });
    },
  });

  const actualizar = useMutation({
    mutationFn: async ({ id, cambios }: { id: string; cambios: Record<string, unknown> }) => {
      await axiosInstance.put(`/catalogos/${id}`, cambios);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["catalogos", tipo] }),
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Catálogos" />

      <Card title="Tipo de catálogo">
        <div className="flex max-w-xl flex-wrap items-end gap-3">
          <Field label="Tipo">
            <Input
              list="tipos-catalogo"
              required
              value={tipo}
              onChange={(e) => setTipo(e.target.value)}
            />
          </Field>
          <datalist id="tipos-catalogo">
            {TIPOS_SUGERIDOS.map((t) => (
              <option key={t} value={t} />
            ))}
          </datalist>
          <div className="flex gap-1 pb-1.5">
            {TIPOS_SUGERIDOS.map((t) => (
              <Button key={t} variant="secondary" onClick={() => setTipo(t)}>
                {t}
              </Button>
            ))}
          </div>
        </div>
      </Card>

      {tipo && (
        <PermissionGate perm="catalogos.editar">
          <Card title={`Nuevo valor en "${tipo}"`}>
            <form
              className="flex flex-wrap items-end gap-3"
              onSubmit={(e) => {
                e.preventDefault();
                crear.mutate();
              }}
            >
              <Field label="Código">
                <Input required value={codigo} onChange={(e) => setCodigo(e.target.value)} />
              </Field>
              <Field label="Etiqueta">
                <Input required value={etiqueta} onChange={(e) => setEtiqueta(e.target.value)} />
              </Field>
              <Field label="Orden">
                <Input
                  type="number"
                  value={orden}
                  onChange={(e) => setOrden(e.target.value)}
                  className="w-24"
                />
              </Field>
              <Button type="submit" disabled={crear.isPending}>
                Agregar
              </Button>
              <ErrorText>
                {crear.isError ? "No se pudo crear (¿código duplicado?)" : null}
              </ErrorText>
            </form>
          </Card>
        </PermissionGate>
      )}

      <SimpleTable headers={["Código", "Etiqueta", "Orden", "Estado", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : valores.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          valores.map((v) => (
            <tr key={v.id}>
              <td className="px-3 py-2 font-mono text-xs">{v.codigo}</td>
              <td className="px-3 py-2">{v.etiqueta}</td>
              <td className="px-3 py-2">{v.orden}</td>
              <td className="px-3 py-2">
                {v.activo ? <Badge color="green">Activo</Badge> : <Badge>Inactivo</Badge>}
              </td>
              <td className="px-3 py-2">
                <PermissionGate perm="catalogos.editar">
                  <Button
                    variant="secondary"
                    disabled={actualizar.isPending}
                    onClick={() => actualizar.mutate({ id: v.id, cambios: { activo: !v.activo } })}
                  >
                    {v.activo ? "Desactivar" : "Activar"}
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
