"""Tarea Celery que genera el archivo de exportacion en storage/ y marca
el job como completado o con error."""

from __future__ import annotations

import asyncio
import os
import uuid
from datetime import datetime

from app.core.celery_app import celery_app
from app.core.config import get_settings
from app.core.db import AsyncSessionLocal
from app.modules.documentos import service
from app.modules.documentos.models import TrabajoExportacion


async def _generar_archivo(job: TrabajoExportacion) -> str:
    """Genera el archivo fisico del reporte. Placeholder: escribe un XLSX/PDF
    minimo. TODO: reemplazar con la generacion real via XlsxWriter/WeasyPrint
    una vez que M18 Reportes tenga las consultas agregadas definidas."""
    settings = get_settings()
    os.makedirs(settings.storage_path, exist_ok=True)

    nombre_archivo = f"{job.reporte}_{job.id}.{job.formato}"
    ruta_absoluta = os.path.join(settings.storage_path, nombre_archivo)

    if job.formato == "xlsx":
        import xlsxwriter

        workbook = xlsxwriter.Workbook(ruta_absoluta)
        hoja = workbook.add_worksheet(job.reporte[:31])
        hoja.write(0, 0, f"Reporte: {job.reporte}")
        workbook.close()
    else:
        with open(ruta_absoluta, "wb") as archivo:
            archivo.write(f"Reporte: {job.reporte}".encode())

    return nombre_archivo


async def _procesar_exportacion_async(job_id: str) -> None:
    async with AsyncSessionLocal() as session:
        job = await service.obtener_job(session, uuid.UUID(job_id))
        if job is None:
            return

        job.estado = "procesando"
        await session.commit()

        try:
            nombre_archivo = await _generar_archivo(job)
            job.archivo_path = nombre_archivo
            job.estado = "completado"
            job.completado_en = datetime.utcnow()
        except Exception as exc:  # noqa: BLE001
            job.estado = "error"
            job.error = str(exc)

        await session.commit()


@celery_app.task(name="app.modules.documentos.tasks.procesar_exportacion")
def procesar_exportacion(job_id: str) -> None:
    asyncio.run(_procesar_exportacion_async(job_id))
