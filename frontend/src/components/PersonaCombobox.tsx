import { Command } from "cmdk";
import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { axiosInstance } from "@/api/axios-instance";

interface PersonaResultado {
  id: string;
  nombres: string;
  apellidos: string;
  es_miembro: boolean;
}

interface PersonaComboboxProps {
  onSelect: (persona: PersonaResultado) => void;
  placeholder?: string;
}

function useDebouncedValue<T>(value: T, delayMs: number): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

/** Combobox de busqueda de personas con debounce de 250ms -> GET /personas/buscar */
export function PersonaCombobox({ onSelect, placeholder = "Buscar persona..." }: PersonaComboboxProps) {
  const [query, setQuery] = useState("");
  const debouncedQuery = useDebouncedValue(query, 250);

  const { data: resultados = [], isFetching } = useQuery({
    queryKey: ["personas-buscar", debouncedQuery],
    queryFn: async () => {
      const { data } = await axiosInstance.get<PersonaResultado[]>("/personas/buscar", {
        params: { q: debouncedQuery, limit: 15 },
      });
      return data;
    },
    enabled: debouncedQuery.length >= 2,
  });

  return (
    <Command className="rounded-lg border border-slate-200 shadow-sm" shouldFilter={false}>
      <Command.Input
        value={query}
        onValueChange={setQuery}
        placeholder={placeholder}
        className="w-full border-b px-3 py-2 outline-none"
      />
      <Command.List className="max-h-64 overflow-y-auto">
        {isFetching && <Command.Loading>Buscando...</Command.Loading>}
        <Command.Empty className="px-3 py-2 text-sm text-slate-400">
          Sin resultados
        </Command.Empty>
        {resultados.map((persona) => (
          <Command.Item
            key={persona.id}
            value={persona.id}
            onSelect={() => onSelect(persona)}
            className="cursor-pointer px-3 py-2 text-sm aria-selected:bg-slate-100"
          >
            {persona.nombres} {persona.apellidos}
            {persona.es_miembro && <span className="ml-2 text-xs text-blue-600">Miembro</span>}
          </Command.Item>
        ))}
      </Command.List>
    </Command>
  );
}
