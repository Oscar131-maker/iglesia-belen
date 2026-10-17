from __future__ import annotations

import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.documentos import service
from app.modules.documentos.schemas import TrabajoExportacionEstado
from app.modules.documentos.tasks import procesar_exportacion

router = APIRouter(tags=["Documentos"])


@router.get("/exportar/{reporte}", status_code=status.HTTP_202_ACCEPTED)
async def exportar_reporte(
    reporte: str,
    formato: str = Query(default="xlsx", pattern="^(xlsx|pdf)$"),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("documentos.exportar")),
) -> dict[str, str]:
    """Siempre procesa de forma asincrona via Celery (simplifica el
    contrato); el frontend hace polling a GET /jobs/{job_id}. Para reportes
    pequenos esto solo añade una espera corta."""
    job = await service.crear_job(db, reporte, formato)
    await db.commit()

    procesar_exportacion.delay(str(job.id))
    return {"job_id": str(job.id)}


@router.get("/jobs/{job_id}", response_model=TrabajoExportacionEstado)
async def obtener_estado_job(
    job_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("documentos.exportar")),
) -> TrabajoExportacionEstado:
    job = await service.obtener_job(db, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job no encontrado")

    download_url = None
    if job.estado == "completado" and job.archivo_path:
        download_url = service.construir_download_url(job.archivo_path)

    return TrabajoExportacionEstado(
        id=job.id,
        reporte=job.reporte,
        formato=job.formato,
        status=job.estado,
        download_url=download_url,
        error=job.error,
        creado_en=job.creado_en,
        completado_en=job.completado_en,
    )


@router.get("/documentos/descargas/{archivo_path}")
async def descargar_archivo(archivo_path: str, token: str) -> Response:
    if not service.verificar_firma(archivo_path, token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Enlace invalido o expirado")

    ruta = service.ruta_absoluta(archivo_path)
    if not os.path.isfile(ruta):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Archivo no encontrado")

    with open(ruta, "rb") as archivo:
        contenido = archivo.read()

    media_type = "application/pdf" if archivo_path.endswith(".pdf") else (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    return Response(content=contenido, media_type=media_type)
