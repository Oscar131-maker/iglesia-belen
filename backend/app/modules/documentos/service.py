"""Interfaz publica del modulo Documentos (M19).

GET /exportar/{reporte}?formato=xlsx|pdf. Si supera 2000 filas devuelve
202 Accepted con job_id; la tarea Celery escribe en storage/ y el
frontend hace polling a /jobs/{id} para el enlace firmado (HMAC, 24h).
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.documentos.models import TrabajoExportacion

UMBRAL_FILAS_ASINCRONO = 2000


def firmar_descarga(archivo_path: str) -> str:
    """Genera un token `<expira_epoch>.<firma>` para GET /documentos/descargas.
    `archivo_path` es relativo a settings.storage_path."""
    settings = get_settings()
    expira = int(time.time()) + settings.signed_url_ttl_hours * 3600
    mensaje = f"{archivo_path}:{expira}".encode()
    firma = hmac.new(settings.signed_url_secret.encode(), mensaje, hashlib.sha256).hexdigest()
    return f"{expira}.{firma}"


def verificar_firma(archivo_path: str, token: str) -> bool:
    settings = get_settings()
    try:
        expira_str, firma = token.split(".", 1)
        expira = int(expira_str)
    except ValueError:
        return False

    if expira < int(time.time()):
        return False

    mensaje = f"{archivo_path}:{expira}".encode()
    firma_esperada = hmac.new(settings.signed_url_secret.encode(), mensaje, hashlib.sha256).hexdigest()
    return hmac.compare_digest(firma, firma_esperada)


def construir_download_url(archivo_path: str) -> str:
    token = firmar_descarga(archivo_path)
    return f"/api/v1/documentos/descargas/{archivo_path}?token={token}"


async def crear_job(session: AsyncSession, reporte: str, formato: str) -> TrabajoExportacion:
    job = TrabajoExportacion(reporte=reporte, formato=formato, estado="pendiente")
    session.add(job)
    await session.flush()
    return job


async def obtener_job(session: AsyncSession, job_id: uuid.UUID) -> TrabajoExportacion | None:
    return await session.get(TrabajoExportacion, job_id)


def ruta_absoluta(archivo_path: str) -> str:
    settings = get_settings()
    return os.path.join(settings.storage_path, archivo_path)
