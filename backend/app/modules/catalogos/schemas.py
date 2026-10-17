from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict


class CatalogoValorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tipo: str
    codigo: str
    etiqueta: str
    orden: int
    activo: bool
    padre_id: uuid.UUID | None = None


class CatalogoValorCreateRequest(BaseModel):
    tipo: str
    codigo: str
    etiqueta: str
    orden: int = 0
    padre_id: uuid.UUID | None = None


class CatalogoValorUpdateRequest(BaseModel):
    etiqueta: str | None = None
    orden: int | None = None
    activo: bool | None = None
