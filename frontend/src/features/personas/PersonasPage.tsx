import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { PersonaCombobox } from "@/components/PersonaCombobox";
import { PermissionGate } from "@/components/PermissionGate";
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
  codigo_miembro: number | null;
  nombres: string;
  apellidos: string;
  es_miembro: boolean;
  fecha_nacimiento: string | null;
  categoria: string | null;
  campo_id: string | null;
}

interface Campo {
  id: string;
  nombre: string;
}

interface PersonaLista {
  items: Persona[];
  total: number;
}

const PAGE_SIZE = 25;

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

function NuevaPersonaForm({ onCreada }: { onCreada: (p: Persona) => void }) {
  const queryClient = useQueryClient();
  const [nombres, setNombres] = useState("");
  const [apellidos, setApellidos] = useState("");
  const [esMiembro, setEsMiembro] = useState(false);
  const [fechaNacimiento, setFechaNacimiento] = useState("");

  const mutation = useMutation({
    mutationFn: async () => {
      const { data } = await axiosInstance.post<Persona>("/personas", {
        nombres,
        apellidos,
        es_miembro: esMiembro,
        fecha_nacimiento: fechaNacimiento || null,
      });
      return data;
    },
    onSuccess: (persona) => {
      queryClient.invalidateQueries({ queryKey: ["personas"] });
      onCreada(persona);
    },
  });

  return (
    <form
      className="grid max-w-lg grid-cols-2 gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        mutation.mutate();
      }}
    >
      <Field label="Nombres">
        <Input required value={nombres} onChange={(e) => setNombres(e.target.value)} />
      </Field>
      <Field label="Apellidos">
        <Input required value={apellidos} onChange={(e) => setApellidos(e.target.value)} />
      </Field>
      <Field label="Fecha de nacimiento">
        <Input
          type="date"
          value={fechaNacimiento}
          onChange={(e) => setFechaNacimiento(e.target.value)}
        />
      </Field>
      <label className="flex items-end gap-2 pb-1.5 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={esMiembro}
          onChange={(e) => setEsMiembro(e.target.checked)}
        />
        Es miembro
      </label>
      <div className="col-span-2 flex items-center gap-3">
        <Button type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? "Guardando..." : "Guardar persona"}
        </Button>
        <ErrorText>{mutation.isError ? "No se pudo crear la persona" : null}</ErrorText>
      </div>
    </form>
  );
}

function FusionarForm() {
  const queryClient = useQueryClient();
  const [origen, setOrigen] = useState<{ id: string; nombres: string; apellidos: string } | null>(null);
  const [destino, setDestino] = useState<{ id: string; nombres: string; apellidos: string } | null>(null);
  const [confirmar, setConfirmar] = useState(false);

  const mutation = useMutation({
    mutationFn: async () => {
      await axiosInstance.post("/personas/fusionar", {
        persona_origen_id: origen!.id,
        persona_destino_id: destino!.id,
      });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["personas"] });
      setOrigen(null);
      setDestino(null);
      setConfirmar(false);
    },
  });

  return (
    <div className="max-w-xl space-y-3">
      <p className="text-xs text-slate-500">
        La persona origen se fusiona dentro de la destino: sus asistencias,
        comprobantes, cargos y registros se reasignan y la origen deja de aparecer.
      </p>
      <Field label="Persona origen (se elimina)">
        <PersonaCombobox onSelect={(p) => setOrigen(p)} placeholder="Buscar origen..." />
      </Field>
      {origen && (
        <p className="text-sm">
          Origen: <b>{origen.nombres} {origen.apellidos}</b>
        </p>
      )}
      <Field label="Persona destino (permanece)">
        <PersonaCombobox onSelect={(p) => setDestino(p)} placeholder="Buscar destino..." />
      </Field>
      {destino && (
        <p className="text-sm">
          Destino: <b>{destino.nombres} {destino.apellidos}</b>
        </p>
      )}
      <label className="flex items-center gap-2 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={confirmar}
          onChange={(e) => setConfirmar(e.target.checked)}
        />
        Confirmo que deseo fusionar (accion irreversible)
      </label>
      <div className="flex items-center gap-3">
        <Button
          variant="danger"
          disabled={!origen || !destino || !confirmar || origen?.id === destino?.id || mutation.isPending}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? "Fusionando..." : "Fusionar"}
        </Button>
        {mutation.isSuccess && <span className="text-sm text-green-600">Fusion completada</span>}
        <ErrorText>{mutation.isError ? "No se pudo fusionar" : null}</ErrorText>
      </div>
    </div>
  );
}

export function PersonasPage() {
  const navigate = useNavigate();
  const [query, setQuery] = useState("");
  const [soloMiembros, setSoloMiembros] = useState(false);
  const [campoId, setCampoId] = useState("");
  const [page, setPage] = useState(0);
  const [mostrarNueva, setMostrarNueva] = useState(false);
  const debounced = useDebouncedValue(query, 250);
  const buscando = debounced.trim().length >= 2;

  const { data: campos = [] } = useQuery({
    queryKey: ["campos"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Campo[]>("/campos");
      return data;
    },
  });

  const { data: lista, isFetching: cargandoLista } = useQuery({
    queryKey: ["personas", "lista", soloMiembros, campoId, page],
    queryFn: async () => {
      const { data } = await axiosInstance.get<PersonaLista>("/personas", {
        params: {
          es_miembro: soloMiembros ? true : undefined,
          campo_id: campoId || undefined,
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,
        },
      });
      return data;
    },
    enabled: !buscando,
  });

  const { data: resultados = [], isFetching: cargandoBusqueda } = useQuery({
    queryKey: ["personas", "buscar", debounced],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Persona[]>("/personas/buscar", {
        params: { q: debounced, limit: 25 },
      });
      return data;
    },
    enabled: buscando,
  });

  const filas: Persona[] = buscando ? resultados : (lista?.items ?? []);
  const totalPages = Math.max(1, Math.ceil((lista?.total ?? 0) / PAGE_SIZE));

  return (
    <div className="space-y-4">
      <PageHeader title="Personas">
        <PermissionGate perm="personas.editar">
          <Button variant="secondary" onClick={() => setMostrarNueva((v) => !v)}>
            {mostrarNueva ? "Ocultar formulario" : "Nueva persona"}
          </Button>
        </PermissionGate>
      </PageHeader>

      {mostrarNueva && (
        <Card title="Nueva persona">
          <NuevaPersonaForm onCreada={() => setMostrarNueva(false)} />
        </Card>
      )}

      <div className="flex max-w-xl items-center gap-4">
        <Input
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setPage(0);
          }}
          placeholder="Buscar por nombre..."
        />
        <label className="flex shrink-0 items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={soloMiembros}
            onChange={(e) => {
              setSoloMiembros(e.target.checked);
              setPage(0);
            }}
          />
          Solo miembros
        </label>
        {campos.length > 0 && (
          <Select
            value={campoId}
            onChange={(e) => {
              setCampoId(e.target.value);
              setPage(0);
            }}
            className="w-44"
          >
            <option value="">Todos los campos</option>
            {campos.map((c) => (
              <option key={c.id} value={c.id}>{c.nombre}</option>
            ))}
          </Select>
        )}
      </div>

      <SimpleTable headers={["Código", "Nombre", "Categoría", "Miembro", "Nacimiento"]}>
        {cargandoLista || cargandoBusqueda ? (
          <EmptyRow colSpan={5}>Cargando...</EmptyRow>
        ) : filas.length === 0 ? (
          <EmptyRow colSpan={5} />
        ) : (
          filas.map((p) => (
            <tr
              key={p.id}
              className="cursor-pointer hover:bg-slate-50"
              onClick={() => navigate(`/personas/${p.id}`)}
            >
              <td className="px-3 py-2 text-slate-500">
                {p.codigo_miembro ?? "-"}
              </td>
              <td className="px-3 py-2">
                {p.nombres} {p.apellidos}
              </td>
              <td className="px-3 py-2">{fmtEtiqueta(p.categoria)}</td>
              <td className="px-3 py-2">
                {p.es_miembro ? <Badge color="blue">Miembro</Badge> : <Badge>Visita</Badge>}
              </td>
              <td className="px-3 py-2">{fmtFecha(p.fecha_nacimiento)}</td>
            </tr>
          ))
        )}
      </SimpleTable>

      {!buscando && (
        <div className="flex items-center gap-3 text-sm text-slate-600">
          <Button variant="secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>
            Anterior
          </Button>
          <span>
            Pagina {page + 1} de {totalPages} ({lista?.total ?? 0} personas)
          </span>
          <Button
            variant="secondary"
            disabled={page + 1 >= totalPages}
            onClick={() => setPage(page + 1)}
          >
            Siguiente
          </Button>
        </div>
      )}

      <PermissionGate perm="personas.fusionar">
        <Card title="Fusionar duplicados">
          <FusionarForm />
        </Card>
      </PermissionGate>
    </div>
  );
}
