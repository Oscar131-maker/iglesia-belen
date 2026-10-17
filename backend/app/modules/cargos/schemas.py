from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict


class TipoCargoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    tipo: str = "otro"
    activo: bool


class TipoCargoCreateRequest(BaseModel):
    nombre: str
    tipo: str = "otro"


class TipoCargoUpdateRequest(BaseModel):
    nombre: str | None = None
    tipo: str | None = None
    activo: bool | None = None


class AsignacionCargoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    persona_id: uuid.UUID
    tipo_cargo_id: uuid.UUID
    tipo_cargo_nombre: str | None = None
    tipo_cargo_tipo: str | None = None
    asignacion_especifica: str | None = None
    dependencia: str | None = None
    lider_persona_id: uuid.UUID | None = None
    lider_nombres: str | None = None
    lider_apellidos: str | None = None
    fecha_inicio: date
    fecha_fin: date | None = None
    motivo_finalizacion: str | None = None
    observaciones: str | None = None
    suspendido: bool


class AsignarCargoRequest(BaseModel):
    persona_id: uuid.UUID
    tipo_cargo_id: uuid.UUID
    fecha_inicio: date
    asignacion_especifica: str | None = None
    dependencia: str | None = None
    lider_persona_id: uuid.UUID | None = None
    observaciones: str | None = None


class FinalizarCargoRequest(BaseModel):
    fecha_fin: date
    motivo_finalizacion: str | None = None
