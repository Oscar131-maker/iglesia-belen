import { axiosInstance } from "@/api/axios-instance";

/** Convierte un codigo snake_case/kebab a etiqueta legible: "motivo_baja" -> "Motivo Baja". */
export function fmtEtiqueta(codigo: string | null | undefined): string {
  if (!codigo) return "-";
  return codigo
    .split(/[_\-\s]+/)
    .filter(Boolean)
    .map((p) => p.charAt(0).toUpperCase() + p.slice(1).toLowerCase())
    .join(" ");
}

/** Formatea "YYYY-MM-DD" como "DD/MM/YYYY" sin problemas de zona horaria. */
export function fmtFecha(fecha: string | null | undefined): string {
  if (!fecha) return "-";
  const [anio, mes, dia] = fecha.split("-");
  return `${dia}/${mes}/${anio}`;
}

export function fmtFechaHora(iso: string | null | undefined): string {
  if (!iso) return "-";
  return new Date(iso).toLocaleString("es", { dateStyle: "short", timeStyle: "short" });
}

/**
 * Descarga un archivo protegido por JWT (XLSX/PDF). No se puede usar
 * window.open directo porque el endpoint exige el header Authorization.
 * `nuevaPestana` abre el blob en vez de forzar descarga (util para PDF).
 */
export async function descargarArchivo(
  path: string,
  params: Record<string, unknown> = {},
  nombreFallback = "archivo",
  nuevaPestana = false
) {
  const { data, headers } = await axiosInstance.get(path, {
    params,
    responseType: "blob",
  });
  const dispo = headers["content-disposition"] as string | undefined;
  const nombre = /filename="?([^";]+)"?/.exec(dispo ?? "")?.[1]?.trim() ?? nombreFallback;
  const url = URL.createObjectURL(data);
  if (nuevaPestana) {
    window.open(url, "_blank");
  } else {
    const a = document.createElement("a");
    a.href = url;
    a.download = nombre;
    a.click();
  }
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
