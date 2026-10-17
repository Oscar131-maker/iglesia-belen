"""Interfaz publica del modulo Justificacion de Ausencias.

Los dias cubiertos por una justificacion cuentan como asistencia a los
efectos de la validacion del estado de membresia (M13) y del calculo de
voz y voto (M14): `fechas_cubiertas` es la funcion que consumen esos
modulos.
"""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.justificaciones.models import Justificacion


async def crear(
    session: AsyncSession,
    persona_id: uuid.UUID,
    fecha_notificacion: date,
    fecha_desde: date,
    fecha_hasta: date,
    motivo: str,
    comentarios: str | None = None,
) -> Justificacion:
    justificacion = Justificacion(
        persona_id=persona_id,
        fecha_notificacion=fecha_notificacion,
        fecha_desde=fecha_desde,
        fecha_hasta=fecha_hasta,
        motivo=motivo,
        comentarios=comentarios,
    )
    session.add(justificacion)
    await session.flush()
    return justificacion


async def listar(
    session: AsyncSession, persona_id: uuid.UUID | None = None
) -> list[Justificacion]:
    stmt = select(Justificacion).order_by(Justificacion.fecha_desde.desc())
    if persona_id is not None:
        stmt = stmt.where(Justificacion.persona_id == persona_id)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def eliminar(session: AsyncSession, justificacion_id: uuid.UUID) -> None:
    justificacion = await session.get(Justificacion, justificacion_id)
    if justificacion is None:
        raise ValueError("Justificacion no encontrada")
    await session.delete(justificacion)


async def fechas_cubiertas(
    session: AsyncSession, persona_id: uuid.UUID, desde: date, hasta: date
) -> set[date]:
    """Fechas dentro de [desde, hasta] cubiertas por alguna justificacion
    de la persona. Los consumidores (M13, M14) las tratan como dias
    asistidos."""
    stmt = select(Justificacion.fecha_desde, Justificacion.fecha_hasta).where(
        Justificacion.persona_id == persona_id,
        Justificacion.fecha_desde <= hasta,
        Justificacion.fecha_hasta >= desde,
    )
    result = await session.execute(stmt)
    fechas: set[date] = set()
    for fecha_desde, fecha_hasta in result:
        inicio = max(fecha_desde, desde)
        fin = min(fecha_hasta, hasta)
        dia = inicio
        while dia <= fin:
            fechas.add(dia)
            dia += timedelta(days=1)
    return fechas
