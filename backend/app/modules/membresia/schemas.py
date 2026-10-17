from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class RegistroMembresiaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    persona_id: uuid.UUID
    estado: str
    categoria: str | None = None
    porcentaje_asistencia: int | None = None
    inasistencias_consecutivas: int
    en_proceso_disciplinario: bool
    en_restauracion: bool
    motivo_baja: str | None = None
    fecha_baja: date | None = None
    inicio_restauracion: date | None = None
    fecha_restauracion: date | None = None
    actualizado_en: datetime


class HistorialEstadoMembresiaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    persona_id: uuid.UUID
    estado_anterior: str
    estado_nuevo: str
    fecha: datetime


class BajaRequest(BaseModel):
    motivo: str
