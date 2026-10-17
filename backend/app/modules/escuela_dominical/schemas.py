from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, model_validator


class ClaseEDOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    activo: bool


class ClaseEDCreateRequest(BaseModel):
    nombre: str


class RegistroEDOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    fecha: date
    tiempo: str
    clase_id: uuid.UUID
    persona_id: uuid.UUID
    numero_comprobante: int
    orden_en_sesion: int
    capitulos_leidos: int
    biblia: bool
    personas_evangelizadas: int
    observaciones: str | None = None
    creado_en: datetime


class RegistroEDDetalleOut(BaseModel):
    """Fila de la tabla consolidada (pag. 7): NumReg, Fecha, Tiempo ED,
    Clase, Capitulos Leidos, Biblia, Personas Evangelizadas, Observacion."""

    id: uuid.UUID
    numero_comprobante: int
    orden_en_sesion: int
    persona_id: uuid.UUID
    fecha: date
    tiempo: str
    clase_nombre: str
    nombres: str
    apellidos: str
    es_miembro: bool
    capitulos_leidos: int
    biblia: bool
    personas_evangelizadas: int
    observaciones: str | None = None


class RegistrarEDRequest(BaseModel):
    fecha: date
    tiempo: str
    clase_id: uuid.UUID
    persona_id: uuid.UUID | None = None
    nombres_nuevo: str | None = None
    apellidos_nuevo: str | None = None
    capitulos_leidos: int = 0
    biblia: bool = False
    personas_evangelizadas: int = 0
    observaciones: str | None = None

    @model_validator(mode="after")
    def validar_persona_o_nombre(self) -> RegistrarEDRequest:
        if self.persona_id is None and not (self.nombres_nuevo and self.apellidos_nuevo):
            raise ValueError("Debe indicar persona_id o nombres_nuevo/apellidos_nuevo")
        return self


class ActualizarRegistroEDRequest(BaseModel):
    capitulos_leidos: int | None = None
    biblia: bool | None = None
    personas_evangelizadas: int | None = None
    observaciones: str | None = None
