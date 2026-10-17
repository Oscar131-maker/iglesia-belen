import { useState } from "react";
import { axiosInstance } from "@/api/axios-instance";

interface ExportButtonProps {
  reporte: string;
  formato?: "xlsx" | "pdf";
  label?: string;
}

/**
 * Dispara GET /exportar/{reporte}?formato=. Si el backend responde 202
 * Accepted (archivo grande, procesado en Celery), hace polling a
 * /jobs/{id} hasta obtener el enlace de descarga firmado.
 */
export function ExportButton({ reporte, formato = "xlsx", label = "Exportar" }: ExportButtonProps) {
  const [loading, setLoading] = useState(false);

  async function handleExport() {
    setLoading(true);
    try {
      const response = await axiosInstance.get(`/exportar/${reporte}`, {
        params: { formato },
      });

      if (response.status === 202 && response.data.job_id) {
        await pollJob(response.data.job_id);
      } else if (response.data?.download_url) {
        window.open(response.data.download_url, "_blank");
      }
    } finally {
      setLoading(false);
    }
  }

  async function pollJob(jobId: string) {
    for (let i = 0; i < 60; i++) {
      const { data } = await axiosInstance.get(`/jobs/${jobId}`);
      if (data.status === "completado" && data.download_url) {
        window.open(data.download_url, "_blank");
        return;
      }
      if (data.status === "error") {
        throw new Error(data.error ?? "Error generando el archivo");
      }
      await new Promise((resolve) => setTimeout(resolve, 2000));
    }
  }

  return (
    <button
      onClick={handleExport}
      disabled={loading}
      className="rounded bg-slate-800 px-3 py-1.5 text-sm font-medium text-white hover:bg-slate-700 disabled:opacity-50"
    >
      {loading ? "Generando..." : label}
    </button>
  );
}
