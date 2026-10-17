from __future__ import annotations

import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict


class PersonaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    codigo_miembro: int | None = None
    nombres: str
    apellidos: str
    nombre_corto: str | None = None
    cedula: str | None = None
    fecha_nacimiento: date | None = None
    sexo: str | None = None
    estado_civil: str | None = None
    nacionalidad: str | None = None
    telefono: str | None = None
    email: str | None = None
    direccion: str | None = None
    barrio: str | None = None
    area: str | None = None
    municipio: str | None = None
    departamento: str | None = None
    foto_path: str | None = None
    dones: list[str] = []
    forma_ingreso: str | None = None
    fecha_ingreso: date | None = None
    fecha_conversion: date | None = None
    fecha_bautismo: date | None = None
    iglesia_bautismo: str | None = None
    iglesia_procedencia: str | None = None
    observaciones: str | None = None
    es_miembro: bool
    campo_id: uuid.UUID | None = None
    # Calculados en el router (edad y categoria automatica, pag. 2)
    edad: int | None = None
    categoria: str | None = None


class PersonaBuscarResultado(PersonaOut):
    similarity: float


class PersonaListaOut(BaseModel):
    items: list[PersonaOut]
    total: int


class PersonaCreateRequest(BaseModel):
    nombres: str
    apellidos: str
    es_miembro: bool = False
    fecha_nacimiento: date | None = None
    nombre_corto: str | None = None
    cedula: str | None = None
    sexo: str | None = None
    estado_civil: str | None = None
    nacionalidad: str | None = None
    telefono: str | None = None
    email: str | None = None
    direccion: str | None = None
    barrio: str | None = None
    area: str | None = None
    municipio: str | None = None
    departamento: str | None = None
    forma_ingreso: str | None = None
    fecha_ingreso: date | None = None
    fecha_conversion: date | None = None
    fecha_bautismo: date | None = None
    iglesia_bautismo: str | None = None
    iglesia_procedencia: str | None = None
    observaciones: str | None = None
    dones: list[str] = []
    campo_id: uuid.UUID | None = None


class PersonaUpdateRequest(BaseModel):
    nombres: str | None = None
    apellidos: str | None = None
    nombre_corto: str | None = None
    cedula: str | None = None
    fecha_nacimiento: date | None = None
    sexo: str | None = None
    estado_civil: str | None = None
    nacionalidad: str | None = None
    telefono: str | None = None
    email: str | None = None
    direccion: str | None = None
    barrio: str | None = None
    area: str | None = None
    municipio: str | None = None
    departamento: str | None = None
    forma_ingreso: str | None = None
    fecha_ingreso: date | None = None
    fecha_conversion: date | None = None
    fecha_bautismo: date | None = None
    iglesia_bautismo: str | None = None
    iglesia_procedencia: str | None = None
    observaciones: str | None = None
    dones: list[str] | None = None
    es_miembro: bool | None = None
    campo_id: uuid.UUID | None = None


class FusionarPersonasRequest(BaseModel):
    persona_origen_id: uuid.UUID
    persona_destino_id: uuid.UUID


class VinculoFamiliarOut(BaseModel):
    id: uuid.UUID
    otro_id: uuid.UUID
    parentesco: str
    inverso: bool
    familiar_nombres: str
    familiar_apellidos: str


class VinculoFamiliarCreateRequest(BaseModel):
    familiar_id: uuid.UUID
    parentesco: str
