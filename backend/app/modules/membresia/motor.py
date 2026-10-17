"""Logica pura del motor de estados de membresia (M13).

Sin I/O: recibe datos ya cargados y devuelve el nuevo estado. Implementa
las reglas de la pag. 4 del documento de requerimientos:

- Activo: >=50% de asistencia a los cultos oficiales en los ultimos 3
  meses (los dias justificados cuentan como asistidos, computados por el
  service antes de llegar aqui).
- Inactivo: <50% en el mismo periodo.
- Exentos de pasar a inactivo: ancianos, hermanos con justificacion que
  cubre el deficit y miembros nuevos (el service los marca `exento`).
- Baja y restauracion son transiciones manuales: el motor nunca saca a
  una persona de "baja"; eso solo lo hace la accion de activacion.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class EstadoMembresia(StrEnum):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    DISCIPLINA = "disciplina"
    RESTAURACION = "restauracion"
    BAJA = "baja"


class CategoriaAsistencia(StrEnum):
    """Categorias del reporte de membresia (pag. 4)."""

    CONSTANTE = "constante"      # 75-100%
    REGULAR = "regular"          # 51-74%
    INCONSTANTE = "inconstante"  # 30-50%
    IRREGULAR = "irregular"      # 1-29%
    AUSENTE = "ausente"          # 0%


UMBRAL_ACTIVO = 50.0


@dataclass
class InsumoCalculoEstado:
    miembro_id: str
    estado_actual: EstadoMembresia
    inasistencias_consecutivas: int
    en_proceso_disciplinario: bool
    en_restauracion: bool
    fecha_referencia: date
    # % de cultos oficiales asistidos/justificados en los ultimos 3 meses.
    # None cuando no hay datos para calcular (sin cultos en el periodo).
    porcentaje_asistencia: float | None = None
    # True para ancianos, miembros nuevos y hermanos cuya justificacion
    # cubre la totalidad del deficit (pag. 4).
    exento: bool = False


def calcular_nuevo_estado(insumo: InsumoCalculoEstado) -> EstadoMembresia:
    # La baja solo se revierte con la accion manual de activacion.
    if insumo.estado_actual == EstadoMembresia.BAJA:
        return EstadoMembresia.BAJA
    if insumo.en_proceso_disciplinario:
        return EstadoMembresia.DISCIPLINA
    if insumo.en_restauracion:
        return EstadoMembresia.RESTAURACION
    if insumo.porcentaje_asistencia is not None:
        if insumo.exento or insumo.porcentaje_asistencia >= UMBRAL_ACTIVO:
            return EstadoMembresia.ACTIVO
        return EstadoMembresia.INACTIVO
    if insumo.inasistencias_consecutivas >= 12:
        return EstadoMembresia.INACTIVO
    return EstadoMembresia.ACTIVO


def categorizar_asistencia(porcentaje: float | None) -> CategoriaAsistencia | None:
    if porcentaje is None:
        return None
    if porcentaje >= 75:
        return CategoriaAsistencia.CONSTANTE
    if porcentaje >= 51:
        return CategoriaAsistencia.REGULAR
    if porcentaje >= 30:
        return CategoriaAsistencia.INCONSTANTE
    if porcentaje >= 1:
        return CategoriaAsistencia.IRREGULAR
    return CategoriaAsistencia.AUSENTE
