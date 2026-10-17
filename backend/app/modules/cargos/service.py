"""Interfaz publica del modulo Cargos (M07)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.cargos.models import AsignacionCargo, TipoCargo


async def listar_tipos(session: AsyncSession, solo_activos: bool = True) -> list[TipoCargo]:
    stmt = select(TipoCargo)
    if solo_activos:
        stmt = stmt.where(TipoCargo.activo.is_(True))
    stmt = stmt.order_by(TipoCargo.tipo, TipoCargo.nombre)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def crear_tipo(
    session: AsyncSession, nombre: str, tipo: str = "otro"
) -> TipoCargo:
    tipo_cargo = TipoCargo(nombre=nombre, tipo=tipo)
    session.add(tipo_cargo)
    await session.flush()
    return tipo_cargo


async def actualizar_tipo(
    session: AsyncSession, tipo_cargo_id: uuid.UUID, cambios: dict[str, Any]
) -> TipoCargo:
    tipo_cargo = await session.get(TipoCargo, tipo_cargo_id)
    if tipo_cargo is None:
        raise ValueError("Tipo de cargo no encontrado")
    for campo, valor in cambios.items():
        if campo in ("nombre", "tipo", "activo") and valor is not None:
            setattr(tipo_cargo, campo, valor)
    return tipo_cargo


def _fecha_fin_comision(fecha_inicio: date) -> date:
    """Las comisiones de trabajo tienen vigencia de 2 años a partir del 1er
    domingo del año, finalizando el 31 de diciembre del segundo año
    (pag. 3)."""
    return date(fecha_inicio.year + 1, 12, 31)


async def listar_por_persona(session: AsyncSession, persona_id: uuid.UUID) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT a.id, a.persona_id, a.tipo_cargo_id, a.asignacion_especifica,
               a.dependencia, a.lider_persona_id,
               l.nombres AS lider_nombres, l.apellidos AS lider_apellidos,
               a.fecha_inicio, a.fecha_fin, a.motivo_finalizacion,
               a.observaciones, a.suspendido,
               t.nombre AS tipo_cargo_nombre, t.tipo AS tipo_cargo_tipo
        FROM asignaciones_cargo a
        JOIN tipos_cargo t ON t.id = a.tipo_cargo_id
        LEFT JOIN personas l ON l.id = a.lider_persona_id
        WHERE a.persona_id = :pid
        ORDER BY a.fecha_inicio DESC
        """
    )
    result = await session.execute(sql, {"pid": persona_id})
    return [dict(row._mapping) for row in result]


async def asignar(
    session: AsyncSession,
    persona_id: uuid.UUID,
    tipo_cargo_id: uuid.UUID,
    fecha_inicio: date,
    asignacion_especifica: str | None = None,
    dependencia: str | None = None,
    lider_persona_id: uuid.UUID | None = None,
    observaciones: str | None = None,
) -> AsignacionCargo:
    tipo_cargo = await session.get(TipoCargo, tipo_cargo_id)
    if tipo_cargo is None:
        raise ValueError("Tipo de cargo no encontrado")

    # Las comisiones de trabajo tienen periodo de vigencia automatico.
    fecha_fin = _fecha_fin_comision(fecha_inicio) if tipo_cargo.tipo == "comisiones" else None

    asignacion = AsignacionCargo(
        persona_id=persona_id,
        tipo_cargo_id=tipo_cargo_id,
        asignacion_especifica=asignacion_especifica,
        dependencia=dependencia,
        lider_persona_id=lider_persona_id,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        observaciones=observaciones,
    )
    session.add(asignacion)
    await session.flush()
    return asignacion


async def finalizar(
    session: AsyncSession,
    asignacion_id: uuid.UUID,
    fecha_fin: date,
    motivo_finalizacion: str | None = None,
) -> AsignacionCargo:
    asignacion = await session.get(AsignacionCargo, asignacion_id)
    if asignacion is None:
        raise ValueError("Asignacion de cargo no encontrada")
    asignacion.fecha_fin = fecha_fin
    asignacion.motivo_finalizacion = motivo_finalizacion
    return asignacion


async def suspender_cargos_vigentes(session: AsyncSession, persona_id: uuid.UUID) -> None:
    """Suspende (sin cerrar) todos los cargos vigentes de una persona.
    Invocado por el handler sincrono de RestauracionIniciada (ver
    events.py) dentro de la misma transaccion que inicia la restauracion."""
    stmt = select(AsignacionCargo).where(
        AsignacionCargo.persona_id == persona_id,
        AsignacionCargo.fecha_fin.is_(None),
        AsignacionCargo.suspendido.is_(False),
    )
    result = await session.execute(stmt)
    for asignacion in result.scalars():
        asignacion.suspendido = True
