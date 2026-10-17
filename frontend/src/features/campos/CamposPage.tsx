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

interface Campo {
  id: string;
  nombre: string;
  activo: boolean;
}

export function CamposPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [nombre, setNombre] = useState("");

  const { data: campos = [], isFetching } = useQuery({
    queryKey: ["campos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Campo[]>("/campos", {
        params: { solo_activos: false },
      });
      return data;
    },
    enabled: hasPermission("campos.ver"),
  });

  const crear = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/campos", { nombre });
    },
    onSuccess: () => {
      setNombre("");
      queryClient.invalidateQueries({ queryKey: ["campos"] });
    },
  });

  const actualizar = useMutation({
    mutationFn: async ({ campo, cambios }: { campo: Campo; cambios: Partial<Campo> }) => {
      await axiosInstance.put(`/campos/${campo.id}`, cambios);
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["campos"] }),
  });

  return (
    <div className="space-y-4">
      <PageHeader title="Campos eclesiásticos" />

      <PermissionGate perm="campos.editar">
        <Card title="Nuevo campo">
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
            <ErrorText>{crear.isError ? "No se pudo crear" : null}</ErrorText>
          </form>
        </Card>
      </PermissionGate>

      <SimpleTable headers={["Nombre", "Estado", ""]}>
        {isFetching ? (
          <EmptyRow colSpan={3}>Cargando...</EmptyRow>
        ) : campos.length === 0 ? (
          <EmptyRow colSpan={3} />
        ) : (
          campos.map((c) => (
            <tr key={c.id}>
              <td className="px-3 py-2">{c.nombre}</td>
              <td className="px-3 py-2">
                {c.activo ? <Badge color="green">Activo</Badge> : <Badge>Inactivo</Badge>}
              </td>
              <td className="px-3 py-2">
                <PermissionGate perm="campos.editar">
                  <Button
                    variant="secondary"
                    disabled={actualizar.isPending}
                    onClick={() => actualizar.mutate({ campo: c, cambios: { activo: !c.activo } })}
                  >
                    {c.activo ? "Desactivar" : "Activar"}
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
