from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ExportarResponse(BaseModel):
    """Respuesta sincrona (archivo pequeno, listo de inmediato)."""

    download_url: str


class TrabajoExportacionAceptado(BaseModel):
    job_id: uuid.UUID


class TrabajoExportacionEstado(BaseModel):
    """El campo se llama `status` (no `estado`) para calzar con el contrato
    que ya consume el frontend (ver src/components/ExportButton.tsx)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    reporte: str
    formato: str
    status: str
    download_url: str | None = None
    error: str | None = None
    creado_en: datetime
    completado_en: datetime | None = None
