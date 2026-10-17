from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ParametroOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    clave: str
    valor: Any
    descripcion: str
    actualizado_en: datetime


class ParametroUpdateRequest(BaseModel):
    valor: Any
    descripcion: str | None = None


# Modelos Pydantic por clave para validar el tipo de cada parametro antes
# de persistirlo. Agregar una entrada aqui por cada nueva clave del
# catalogo de parametros del sistema.
class InasistenciasMaximasValor(BaseModel):
    cantidad: int


class HorarioCultoValor(BaseModel):
    dia_semana: int
    hora_inicio: str
    hora_fin: str


PARAMETRO_SCHEMAS: dict[str, type[BaseModel]] = {
    "membresia.inasistencias_maximas": InasistenciasMaximasValor,
    "cultos.horario_principal": HorarioCultoValor,
}


def validar_valor(clave: str, valor: Any) -> Any:
    """Valida `valor` contra el esquema Pydantic registrado para `clave`.
    Si la clave no tiene esquema registrado, se acepta tal cual (JSON libre)."""
    esquema = PARAMETRO_SCHEMAS.get(clave)
    if esquema is None:
        return valor
    return esquema.model_validate(valor).model_dump()
