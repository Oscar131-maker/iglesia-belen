import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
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

interface Usuario {
  id: string;
  email: string;
  nombre_completo: string;
  activo: boolean;
  campo_id: string | null;
  roles: string[];
}

interface Rol {
  id: string;
  nombre: string;
  permisos: string[];
}

interface Permiso {
  codigo: string;
  descripcion: string;
}

interface Campo {
  id: string;
  nombre: string;
}

interface AuditoriaFila {
  id: string;
  tabla: string;
  registro_id: string;
  accion: string;
  diff: Record<string, unknown>;
  usuario_email: string | null;
  usuario_nombre: string | null;
  ip_address: string | null;
  creado_en: string;
}

const ACCIONES_AUDITORIA: Record<string, { color: "green" | "amber" | "red"; label: string }> = {
  insert: { color: "green", label: "Creó" },
  update: { color: "amber", label: "Modificó" },
  delete: { color: "red", label: "Eliminó" },
};

function AuditoriaCard() {
  const { data: filas = [], isFetching } = useQuery({
    queryKey: ["auditoria"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<AuditoriaFila[]>("/auditoria", {
        params: { limit: 200 },
      });
      return data;
    },
  });

  return (
    <Card title="Registro de actividad de usuarios">
      {isFetching ? (
        <p className="text-sm text-slate-500">Cargando...</p>
      ) : (
        <SimpleTable headers={["Fecha", "Usuario", "Acción", "Tabla", "Registro", "IP"]}>
          {filas.length === 0 ? (
            <EmptyRow colSpan={6}>Sin actividad registrada</EmptyRow>
          ) : (
            filas.map((f) => {
              const accion = ACCIONES_AUDITORIA[f.accion] ?? { color: "slate" as const, label: f.accion };
              return (
                <tr key={f.id}>
                  <td className="px-3 py-2 text-xs">{new Date(f.creado_en).toLocaleString("es-NI")}</td>
                  <td className="px-3 py-2">{f.usuario_nombre ?? f.usuario_email ?? "-"}</td>
                  <td className="px-3 py-2"><Badge color={accion.color}>{accion.label}</Badge></td>
                  <td className="px-3 py-2 font-mono text-xs">{f.tabla}</td>
                  <td className="px-3 py-2 font-mono text-xs">{f.registro_id.slice(0, 8)}</td>
                  <td className="px-3 py-2 text-xs text-slate-500">{f.ip_address ?? "-"}</td>
                </tr>
              );
            })
          )}
        </SimpleTable>
      )}
    </Card>
  );
}

export function UsuariosPage() {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const [vista, setVista] = useState<"usuarios" | "roles" | "actividad">("usuarios");

  // Form usuario
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [nombre, setNombre] = useState("");
  const [campoId, setCampoId] = useState("");
  const [rolIdsSel, setRolIdsSel] = useState<string[]>([]);
  const [editandoUsuario, setEditandoUsuario] = useState<string | null>(null);
  const [editRoles, setEditRoles] = useState<string[]>([]);

  // Form rol
  const [nombreRol, setNombreRol] = useState("");
  const [permisosRol, setPermisosRol] = useState<string[]>([]);
  const [editandoRol, setEditandoRol] = useState<string | null>(null);
  const [editPermisos, setEditPermisos] = useState<string[]>([]);

  const puedeAdministrar = hasPermission("iam.administrar");

  const { data: usuarios = [], isFetching } = useQuery({
    queryKey: ["usuarios"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Usuario[]>("/usuarios");
      return data;
    },
    enabled: puedeAdministrar,
  });

  const { data: roles = [] } = useQuery({
    queryKey: ["roles"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Rol[]>("/roles");
      return data;
    },
    enabled: puedeAdministrar,
  });

  const { data: permisos = [] } = useQuery({
    queryKey: ["permisos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Permiso[]>("/permisos");
      return data;
    },
    enabled: puedeAdministrar,
  });

  const { data: campos = [] } = useQuery({
    queryKey: ["campos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Campo[]>("/campos");
      return data;
    },
    enabled: hasPermission("campos.ver"),
  });

  const crearUsuario = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/usuarios", {
        email,
        password,
        nombre_completo: nombre,
        rol_ids: rolIdsSel,
        campo_id: campoId || null,
      });
    },
    onSuccess: () => {
      setEmail("");
      setPassword("");
      setNombre("");
      setRolIdsSel([]);
      setCampoId("");
      queryClient.invalidateQueries({ queryKey: ["usuarios"] });
    },
  });

  const actualizarUsuario = useMutation({
    mutationFn: async ({ id, body }: { id: string; body: Record<string, unknown> }) => {
      await axiosInstance.put(`/usuarios/${id}`, body);
    },
    onSuccess: () => {
      setEditandoUsuario(null);
      queryClient.invalidateQueries({ queryKey: ["usuarios"] });
    },
  });

  const crearRol = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/roles", { nombre: nombreRol, permisos: permisosRol });
    },
    onSuccess: () => {
      setNombreRol("");
      setPermisosRol([]);
      queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
  });

  const actualizarRol = useMutation({
    mutationFn: async ({ id, permisos }: { id: string; permisos: string[] }) => {
      await axiosInstance.put(`/roles/${id}`, { permisos });
    },
    onSuccess: () => {
      setEditandoRol(null);
      queryClient.invalidateQueries({ queryKey: ["roles"] });
    },
  });

  function toggle(lista: string[], valor: string): string[] {
    return lista.includes(valor) ? lista.filter((v) => v !== valor) : [...lista, valor];
  }

  if (!puedeAdministrar) {
    return <p className="text-sm text-slate-500">Sin permisos para administrar usuarios.</p>;
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Usuarios y roles">
        <div className="flex gap-1">
          <Button variant="secondary" onClick={() => setVista("usuarios")} className={vista === "usuarios" ? "bg-slate-800 text-white" : ""}>
            Usuarios
          </Button>
          <Button variant="secondary" onClick={() => setVista("roles")} className={vista === "roles" ? "bg-slate-800 text-white" : ""}>
            Roles
          </Button>
          <Button variant="secondary" onClick={() => setVista("actividad")} className={vista === "actividad" ? "bg-slate-800 text-white" : ""}>
            Actividad
          </Button>
        </div>
      </PageHeader>

      {vista === "actividad" ? (
        <AuditoriaCard />
      ) : vista === "usuarios" ? (
        <>
          <Card title="Nuevo usuario">
            <form
              className="flex max-w-3xl flex-wrap items-end gap-3"
              onSubmit={(e) => {
                e.preventDefault();
                crearUsuario.mutate();
              }}
            >
              <Field label="Email">
                <Input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
              </Field>
              <Field label="Contraseña">
                <Input required type="password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
              </Field>
              <Field label="Nombre completo">
                <Input required value={nombre} onChange={(e) => setNombre(e.target.value)} />
              </Field>
              <Field label="Campo">
                <Select value={campoId} onChange={(e) => setCampoId(e.target.value)}>
                  <option value="">-</option>
                  {campos.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
                </Select>
              </Field>
              <Field label="Roles">
                <div className="flex flex-wrap gap-2">
                  {roles.map((r) => (
                    <label key={r.id} className="flex items-center gap-1 text-sm">
                      <input
                        type="checkbox"
                        checked={rolIdsSel.includes(r.id)}
                        onChange={() => setRolIdsSel(toggle(rolIdsSel, r.id))}
                      />
                      {r.nombre}
                    </label>
                  ))}
                </div>
              </Field>
              <Button type="submit" disabled={crearUsuario.isPending}>
                Crear usuario
              </Button>
              <ErrorText>{crearUsuario.isError ? "No se pudo crear" : null}</ErrorText>
            </form>
          </Card>

          <SimpleTable headers={["Email", "Nombre", "Roles", "Campo", "Estado", ""]}>
            {isFetching ? (
              <EmptyRow colSpan={6}>Cargando...</EmptyRow>
            ) : usuarios.length === 0 ? (
              <EmptyRow colSpan={6} />
            ) : (
              usuarios.map((u) => (
                <tr key={u.id}>
                  <td className="px-3 py-2">{u.email}</td>
                  <td className="px-3 py-2">{u.nombre_completo}</td>
                  <td className="px-3 py-2">
                    {editandoUsuario === u.id ? (
                      <div className="flex flex-wrap gap-1">
                        {roles.map((r) => (
                          <label key={r.id} className="flex items-center gap-1 text-xs">
                            <input
                              type="checkbox"
                              checked={editRoles.includes(r.id)}
                              onChange={() => setEditRoles(toggle(editRoles, r.id))}
                            />
                            {r.nombre}
                          </label>
                        ))}
                      </div>
                    ) : (
                      u.roles.map((r) => <Badge key={r} color="blue">{r}</Badge>)
                    )}
                  </td>
                  <td className="px-3 py-2">
                    {campos.find((c) => c.id === u.campo_id)?.nombre ?? "-"}
                  </td>
                  <td className="px-3 py-2">
                    {u.activo ? <Badge color="green">Activo</Badge> : <Badge color="red">Inactivo</Badge>}
                  </td>
                  <td className="px-3 py-2">
                    <div className="flex gap-1">
                      {editandoUsuario === u.id ? (
                        <>
                          <Button
                            variant="secondary"
                            disabled={actualizarUsuario.isPending}
                            onClick={() => actualizarUsuario.mutate({ id: u.id, body: { rol_ids: editRoles } })}
                          >
                            Guardar
                          </Button>
                          <Button variant="secondary" onClick={() => setEditandoUsuario(null)}>
                            Cancelar
                          </Button>
                        </>
                      ) : (
                        <>
                          <Button
                            variant="secondary"
                            onClick={() => {
                              setEditandoUsuario(u.id);
                              setEditRoles(roles.filter((r) => u.roles.includes(r.nombre)).map((r) => r.id));
                            }}
                          >
                            Roles
                          </Button>
                          <Button
                            variant="secondary"
                            disabled={actualizarUsuario.isPending}
                            onClick={() =>
                              actualizarUsuario.mutate({ id: u.id, body: { activo: !u.activo } })
                            }
                          >
                            {u.activo ? "Desactivar" : "Activar"}
                          </Button>
                        </>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </SimpleTable>
        </>
      ) : (
        <>
          <Card title="Nuevo rol">
            <form
              className="space-y-3"
              onSubmit={(e) => {
                e.preventDefault();
                crearRol.mutate();
              }}
            >
              <div className="flex max-w-md items-end gap-3">
                <Field label="Nombre del rol">
                  <Input required value={nombreRol} onChange={(e) => setNombreRol(e.target.value)} placeholder="ej. secretario" />
                </Field>
                <Button type="submit" disabled={crearRol.isPending}>
                  Crear
                </Button>
                <ErrorText>{crearRol.isError ? "No se pudo crear" : null}</ErrorText>
              </div>
              <div className="grid max-w-4xl grid-cols-2 gap-1 sm:grid-cols-3 lg:grid-cols-4">
                {permisos.map((p) => (
                  <label key={p.codigo} className="flex items-start gap-1.5 text-xs" title={p.descripcion}>
                    <input
                      type="checkbox"
                      className="mt-0.5"
                      checked={permisosRol.includes(p.codigo)}
                      onChange={() => setPermisosRol(toggle(permisosRol, p.codigo))}
                    />
                    <span>
                      <span className="font-mono">{p.codigo}</span>
                      <span className="block text-slate-400">{p.descripcion}</span>
                    </span>
                  </label>
                ))}
              </div>
            </form>
          </Card>

          <SimpleTable headers={["Rol", "Permisos", ""]}>
            {roles.length === 0 ? (
              <EmptyRow colSpan={3} />
            ) : (
              roles.map((r) => (
                <tr key={r.id}>
                  <td className="px-3 py-2 font-medium">{r.nombre}</td>
                  <td className="px-3 py-2">
                    {editandoRol === r.id ? (
                      <div className="grid max-w-3xl grid-cols-2 gap-1 sm:grid-cols-3">
                        {permisos.map((p) => (
                          <label key={p.codigo} className="flex items-center gap-1 text-xs">
                            <input
                              type="checkbox"
                              checked={editPermisos.includes(p.codigo)}
                              onChange={() => setEditPermisos(toggle(editPermisos, p.codigo))}
                            />
                            {p.codigo}
                          </label>
                        ))}
                      </div>
                    ) : (
                      <div className="flex flex-wrap gap-1">
                        {r.permisos.map((p) => <Badge key={p}>{p}</Badge>)}
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    {editandoRol === r.id ? (
                      <div className="flex gap-1">
                        <Button
                          variant="secondary"
                          disabled={actualizarRol.isPending}
                          onClick={() => actualizarRol.mutate({ id: r.id, permisos: editPermisos })}
                        >
                          Guardar
                        </Button>
                        <Button variant="secondary" onClick={() => setEditandoRol(null)}>
                          Cancelar
                        </Button>
                      </div>
                    ) : (
                      <Button
                        variant="secondary"
                        onClick={() => {
                          setEditandoRol(r.id);
                          setEditPermisos(r.permisos);
                        }}
                      >
                        Editar permisos
                      </Button>
                    )}
                  </td>
                </tr>
              ))
            )}
          </SimpleTable>
        </>
      )}
    </div>
  );
}
