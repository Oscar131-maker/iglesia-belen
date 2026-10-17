from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class RegistroVarioCreate(BaseModel):
    tipo: str
    fecha: date
    persona_id: uuid.UUID | None = None
    persona2_id: uuid.UUID | None = None
    detalle: dict[str, Any] = {}
    observaciones: str | None = None


class RegistroVarioUpdate(BaseModel):
    fecha: date | None = None
    persona_id: uuid.UUID | None = None
    persona2_id: uuid.UUID | None = None
    detalle: dict[str, Any] | None = None
    observaciones: str | None = None


class RegistroVarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    fecha: date
    persona_id: uuid.UUID | None
    persona2_id: uuid.UUID | None
    detalle: dict[str, Any]
    observaciones: str | None
    creado_en: datetime


class RegistroVarioDetalleOut(RegistroVarioOut):
    """Misma fila con los nombres de las personas enlazadas."""

    persona_nombre: str | None = None
    persona2_nombre: str | None = None
