"""Interfaz publica del modulo Registros Varios (M19, pag. 9)."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.personas.models import Persona
from app.modules.registros_varios.models import TIPOS_REGISTRO, RegistroVario


async def crear(
    session: AsyncSession,
    tipo: str,
    fecha: date,
    persona_id: uuid.UUID | None = None,
    persona2_id: uuid.UUID | None = None,
    detalle: dict[str, Any] | None = None,
    observaciones: str | None = None,
) -> RegistroVario:
    if tipo not in TIPOS_REGISTRO:
        raise ValueError(f"Tipo invalido: {tipo}")
    registro = RegistroVario(
        tipo=tipo,
        fecha=fecha,
        persona_id=persona_id,
        persona2_id=persona2_id,
        detalle=detalle or {},
        observaciones=observaciones,
    )
    session.add(registro)
    await session.flush()
    return registro


async def listar(
    session: AsyncSession,
    tipo: str | None = None,
    persona_id: uuid.UUID | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    p1 = aliased(Persona)
    p2 = aliased(Persona)
    stmt = (
        select(
            RegistroVario,
            (p1.nombres + " " + p1.apellidos).label("persona_nombre"),
            (p2.nombres + " " + p2.apellidos).label("persona2_nombre"),
        )
        .outerjoin(p1, p1.id == RegistroVario.persona_id)
        .outerjoin(p2, p2.id == RegistroVario.persona2_id)
        .order_by(RegistroVario.fecha.desc(), RegistroVario.creado_en.desc())
        .limit(limit)
    )
    if tipo is not None:
        stmt = stmt.where(RegistroVario.tipo == tipo)
    if persona_id is not None:
        stmt = stmt.where(
            (RegistroVario.persona_id == persona_id)
            | (RegistroVario.persona2_id == persona_id)
        )
    if fecha_desde is not None:
        stmt = stmt.where(RegistroVario.fecha >= fecha_desde)
    if fecha_hasta is not None:
        stmt = stmt.where(RegistroVario.fecha <= fecha_hasta)

    result = await session.execute(stmt)
    filas: list[dict[str, Any]] = []
    for registro, nombre1, nombre2 in result.all():
        fila = {
            c.name: getattr(registro, c.name) for c in RegistroVario.__table__.columns
        }
        fila["persona_nombre"] = nombre1
        fila["persona2_nombre"] = nombre2
        filas.append(fila)
    return filas


async def obtener(session: AsyncSession, registro_id: uuid.UUID) -> RegistroVario:
    registro = await session.get(RegistroVario, registro_id)
    if registro is None:
        raise ValueError("Registro no encontrado")
    return registro


async def actualizar(
    session: AsyncSession,
    registro_id: uuid.UUID,
    fecha: date | None = None,
    persona_id: uuid.UUID | None = None,
    persona2_id: uuid.UUID | None = None,
    detalle: dict[str, Any] | None = None,
    observaciones: str | None = None,
) -> RegistroVario:
    registro = await obtener(session, registro_id)
    if fecha is not None:
        registro.fecha = fecha
    if persona_id is not None:
        registro.persona_id = persona_id
    if persona2_id is not None:
        registro.persona2_id = persona2_id
    if detalle is not None:
        registro.detalle = detalle
    if observaciones is not None:
        registro.observaciones = observaciones
    return registro


async def eliminar(session: AsyncSession, registro_id: uuid.UUID) -> None:
    registro = await obtener(session, registro_id)
    await session.delete(registro)
