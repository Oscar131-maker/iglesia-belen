from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, model_validator


class JustificacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    persona_id: uuid.UUID
    fecha_notificacion: date
    fecha_desde: date
    fecha_hasta: date
    motivo: str
    comentarios: str | None = None
    creado_en: datetime


class JustificacionCreateRequest(BaseModel):
    persona_id: uuid.UUID
    fecha_notificacion: date
    fecha_desde: date
    fecha_hasta: date
    motivo: str
    comentarios: str | None = None

    @model_validator(mode="after")
    def validar_rango(self) -> JustificacionCreateRequest:
        if self.fecha_hasta < self.fecha_desde:
            raise ValueError("fecha_hasta no puede ser anterior a fecha_desde")
        return self
