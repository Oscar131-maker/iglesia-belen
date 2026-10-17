from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class CampoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    activo: bool


class CampoCreateRequest(BaseModel):
    nombre: str


class CampoUpdateRequest(BaseModel):
    nombre: str | None = None
    activo: bool | None = None
