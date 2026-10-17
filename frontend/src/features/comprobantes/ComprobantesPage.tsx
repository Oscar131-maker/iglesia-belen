import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";
import { PersonaCombobox } from "@/components/PersonaCombobox";
import { PermissionGate } from "@/components/PermissionGate";
import { useAuth } from "@/features/auth/useAuth";
import {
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

interface Persona {
  id: string;
  nombres: string;
  apellidos: string;
}

function hoy(): string {
  return new Date().toISOString().slice(0, 10);
}

function useTiposComprobante() {
  const { hasPermission } = useAuth();
  return useQuery({
    queryKey: ["catalogos", "tipo_comprobante"],
    queryFn: async () => {
      const { data } = await axiosInstance.get<CatalogoValor[]>("/catalogos/tipo_comprobante");
      return data;
    },
    enabled: hasPermission("catalogos.ver"),
  });
}

function SelectorTipo({
  tipos,
  value,
  onChange,
}: {
  tipos: CatalogoValor[];
  value: string;
  onChange: (v: string) => void;
}) {
  return tipos.length > 0 ? (
    <Select required value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">Seleccionar...</option>
      {tipos.map((t) => (
        <option key={t.id} value={t.codigo}>
          {t.etiqueta}
        </option>
      ))}
    </Select>
  ) : (
    <Input
      required
      value={value}
      onChange={(e) => onChange(e.target.value)}
      placeholder="diezmo, ofrenda..."
    />
  );
}

function EmitirCard() {
  const queryClient = useQueryClient();
  const { data: tipos = [] } = useTiposComprobante();
  const [persona, setPersona] = useState<Persona | null>(null);
  const [tipoCodigo, setTipoCodigo] = useState("");
  const [monto, setMonto] = useState("");
  const [fecha, setFecha] = useState(hoy());
  const [emitido, setEmitido] = useState<number | null>(null);

  const emitir = useMutation({
    mutationFn: async () => {
      const { data } = await axiosInstance.post<Comprobante>("/comprobantes", {
        persona_id: persona!.id,
        tipo_codigo: tipoCodigo,
        monto,
        fecha,
      });
      return data;
    },
    onSuccess: (data) => {
      setEmitido(data.numero_comprobante);
      setMonto("");
      queryClient.invalidateQueries({ queryKey: ["comprobantes"] });
    },
  });

  return (
    <Card title="Emitir comprobante">
      <div className="max-w-xl space-y-3">
        <Field label="Persona">
          <PersonaCombobox onSelect={setPersona} placeholder="Buscar persona..." />
        </Field>
        {persona && (
          <p className="text-sm">
            Seleccionado: <b>{persona.nombres} {persona.apellidos}</b>{" "}
            <button className="text-slate-500 underline" onClick={() => setPersona(null)}>
              quitar
            </button>
          </p>
        )}
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            emitir.mutate();
          }}
        >
          <Field label="Tipo">
            <SelectorTipo tipos={tipos} value={tipoCodigo} onChange={setTipoCodigo} />
          </Field>
          <Field label="Monto">
            <Input
              required
              type="number"
              step="0.01"
              min="0"
              value={monto}
              onChange={(e) => setMonto(e.target.value)}
            />
          </Field>
          <Field label="Fecha">
            <Input required type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} />
          </Field>
          <Button type="submit" disabled={!persona || emitir.isPending}>
            {emitir.isPending ? "Emitiendo..." : "Emitir"}
          </Button>
        </form>
        {emitido !== null && (
          <p className="text-sm text-green-700">
            Comprobante Nº <b>{emitido}</b> emitido correctamente.
          </p>
        )}
        <ErrorText>{emitir.isError ? "No se pudo emitir el comprobante" : null}</ErrorText>
      </div>
    </Card>
  );
}

function BuscarCard() {
  const { hasPermission } = useAuth();
  const [numero, setNumero] = useState("");
  const [buscado, setBuscado] = useState("");

  const { data, isFetching, isError } = useQuery({
    queryKey: ["comprobantes", "numero", buscado],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Comprobante>(`/comprobantes/${buscado}`);
      return data;
    },
    enabled: hasPermission("comprobantes.ver") && Boolean(buscado),
    retry: false,
  });

  return (
    <Card title="Buscar por número">
      <form
        className="flex max-w-sm items-end gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          setBuscado(numero);
        }}
      >
        <Field label="Número de comprobante">
          <Input
            type="number"
            min="1"
            required
            value={numero}
            onChange={(e) => setNumero(e.target.value)}
          />
        </Field>
        <Button type="submit" variant="secondary" disabled={isFetching}>
          Buscar
        </Button>
      </form>
      {buscado && !isFetching && (
        <div className="mt-3 text-sm">
          {isError ? (
            <span className="text-red-600">Comprobante no encontrado.</span>
          ) : data ? (
            <SimpleTable headers={["Nº", "Tipo", "Monto", "Fecha"]}>
              <tr>
                <td className="px-3 py-2">{data.numero_comprobante}</td>
                <td className="px-3 py-2">{fmtEtiqueta(data.tipo_codigo)}</td>
                <td className="px-3 py-2">{data.monto}</td>
                <td className="px-3 py-2">{fmtFecha(data.fecha)}</td>
              </tr>
            </SimpleTable>
          ) : null}
        </div>
      )}
    </Card>
  );
}

function PorPersonaCard() {
  const { hasPermission } = useAuth();
  const [persona, setPersona] = useState<Persona | null>(null);

  const { data: comprobantes = [], isFetching } = useQuery({
    queryKey: ["comprobantes", "persona", persona?.id],
    queryFn: async () => {
      const { data } = await axiosInstance.get<Comprobante[]>(
        `/comprobantes/personas/${persona!.id}`
      );
      return data;
    },
    enabled: hasPermission("comprobantes.ver") && Boolean(persona),
  });

  return (
    <Card title="Comprobantes por persona">
      <div className="max-w-xl space-y-3">
        <PersonaCombobox onSelect={setPersona} placeholder="Buscar persona..." />
        {persona && (
          <>
            <p className="text-sm">
              <b>{persona.nombres} {persona.apellidos}</b> — {comprobantes.length} comprobante(s)
            </p>
            <SimpleTable headers={["Nº", "Tipo", "Monto", "Fecha"]}>
              {isFetching ? (
                <EmptyRow colSpan={4}>Cargando...</EmptyRow>
              ) : comprobantes.length === 0 ? (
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
          </>
        )}
      </div>
    </Card>
  );
}

export function ComprobantesPage() {
  return (
    <div className="space-y-4">
      <PageHeader title="Comprobantes" />
      <PermissionGate perm="comprobantes.emitir">
        <EmitirCard />
      </PermissionGate>
      <BuscarCard />
      <PorPersonaCard />
    </div>
  );
}
