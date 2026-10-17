from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, model_validator


class TipoCultoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    nombre: str
    clasificacion: str
    dia_semana_oficial: int | None = None
    cuenta_para_membresia: bool
    activo: bool


class TipoCultoCreateRequest(BaseModel):
    nombre: str
    clasificacion: str
    dia_semana_oficial: int | None = None
    cuenta_para_membresia: bool | None = None


class TipoCultoUpdateRequest(BaseModel):
    nombre: str | None = None
    clasificacion: str | None = None
    dia_semana_oficial: int | None = None
    cuenta_para_membresia: bool | None = None
    activo: bool | None = None


class CultoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    fecha: date
    tipo_culto_id: uuid.UUID
    sociedad: str | None = None
    observaciones: str | None = None
    dia_semana: str | None = None


class CultoListaItemOut(BaseModel):
    """Fila del listado de cultos con el nombre/clasificacion del tipo
    resueltos (para selects y tablas de la UI)."""

    id: uuid.UUID
    fecha: date
    tipo_culto_id: uuid.UUID
    tipo_culto_nombre: str
    clasificacion: str
    sociedad: str | None = None
    observaciones: str | None = None
    dia_semana: str


class CultoCreateRequest(BaseModel):
    fecha: date
    tipo_culto_id: uuid.UUID
    sociedad: str | None = None
    observaciones: str | None = None


class CultoUpdateRequest(BaseModel):
    sociedad: str | None = None
    observaciones: str | None = None


class RegistroAsistenciaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    culto_id: uuid.UUID
    persona_id: uuid.UUID
    numero_comprobante: int
    orden_en_culto: int
    observaciones: str | None = None
    creado_en: datetime


class RegistroAsistenciaDetalleOut(BaseModel):
    """Fila de la tabla consolidada de la pag. 6 (NumReg, Fecha, Hermano,
    Culto, Dia, Tipo de Culto, Observacion)."""

    id: uuid.UUID
    numero_comprobante: int
    orden_en_culto: int
    observaciones: str | None = None
    persona_id: uuid.UUID
    fecha: date
    dia_semana: str
    sociedad: str | None = None
    tipo_culto_nombre: str
    clasificacion: str
    nombres: str
    apellidos: str
    es_miembro: bool


class RegistrarAsistenciaRequest(BaseModel):
    culto_id: uuid.UUID
    persona_id: uuid.UUID | None = None
    nombres_nuevo: str | None = None
    apellidos_nuevo: str | None = None
    observaciones: str | None = None

    @model_validator(mode="after")
    def validar_persona_o_nombre(self) -> RegistrarAsistenciaRequest:
        if self.persona_id is None and not (self.nombres_nuevo and self.apellidos_nuevo):
            raise ValueError("Debe indicar persona_id o nombres_nuevo/apellidos_nuevo")
        return self


class ActualizarRegistroRequest(BaseModel):
    observaciones: str | None = None


class NombreUnicoOut(BaseModel):
    """Nombre unico acumulado del historial de asistencia (pag. 6)."""

    id: uuid.UUID
    nombres: str
    apellidos: str
    es_miembro: bool
    total_registros: int
    comprobantes: list[int]
    ultima_asistencia: date | None
