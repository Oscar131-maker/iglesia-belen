from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class SesionVozVotoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    fecha: date
    descripcion: str
    cerrada: bool
    resultado: Any | None = None
    creado_en: datetime
    cerrada_en: datetime | None = None


class CrearSesionRequest(BaseModel):
    fecha: date
    descripcion: str
