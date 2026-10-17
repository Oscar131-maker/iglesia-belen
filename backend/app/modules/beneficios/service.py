"""Interfaz publica del modulo Beneficios (M20, pag. 4)."""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.beneficios.models import CATEGORIAS_BENEFICIO, TIPOS_BENEFICIO, Beneficio
from app.modules.personas.models import Persona


async def crear(
    session: AsyncSession,
    persona_id: uuid.UUID,
    categoria: str,
    tipo: str,
    fecha_inicio: date,
    porcentaje: Decimal | None = None,
    monto_total: Decimal | None = None,
    beneficiarios: str | None = None,
    observaciones: str | None = None,
) -> Beneficio:
    if categoria not in CATEGORIAS_BENEFICIO:
        raise ValueError(f"Categoria invalida: {categoria}")
    if tipo not in TIPOS_BENEFICIO:
        raise ValueError(f"Tipo invalido: {tipo}")
    if await session.get(Persona, persona_id) is None:
        raise ValueError("Persona no encontrada")
    beneficio = Beneficio(
        persona_id=persona_id,
        categoria=categoria,
        tipo=tipo,
        porcentaje=porcentaje,
        monto_total=monto_total,
        beneficiarios=beneficiarios,
        fecha_inicio=fecha_inicio,
        observaciones=observaciones,
    )
    session.add(beneficio)
    await session.flush()
    return beneficio


async def listar(
    session: AsyncSession,
    persona_id: uuid.UUID | None = None,
    categoria: str | None = None,
    solo_activos: bool = False,
    limit: int = 200,
) -> list[dict[str, Any]]:
    stmt = (
        select(Beneficio, (Persona.nombres + " " + Persona.apellidos).label("persona_nombre"))
        .join(Persona, Persona.id == Beneficio.persona_id)
        .order_by(Beneficio.fecha_inicio.desc())
        .limit(limit)
    )
    if persona_id is not None:
        stmt = stmt.where(Beneficio.persona_id == persona_id)
    if categoria is not None:
        stmt = stmt.where(Beneficio.categoria == categoria)
    if solo_activos:
        stmt = stmt.where(Beneficio.activo.is_(True))

    result = await session.execute(stmt)
    filas: list[dict[str, Any]] = []
    for beneficio, nombre in result.all():
        fila = {c.name: getattr(beneficio, c.name) for c in Beneficio.__table__.columns}
        fila["persona_nombre"] = nombre
        filas.append(fila)
    return filas


async def actualizar(
    session: AsyncSession,
    beneficio_id: uuid.UUID,
    porcentaje: Decimal | None = None,
    monto_total: Decimal | None = None,
    beneficiarios: str | None = None,
    fecha_fin: date | None = None,
    activo: bool | None = None,
    observaciones: str | None = None,
) -> Beneficio:
    beneficio = await session.get(Beneficio, beneficio_id)
    if beneficio is None:
        raise ValueError("Beneficio no encontrado")
    if porcentaje is not None:
        beneficio.porcentaje = porcentaje
    if monto_total is not None:
        beneficio.monto_total = monto_total
    if beneficiarios is not None:
        beneficio.beneficiarios = beneficiarios
    if fecha_fin is not None:
        beneficio.fecha_fin = fecha_fin
    if activo is not None:
        beneficio.activo = activo
    if observaciones is not None:
        beneficio.observaciones = observaciones
    return beneficio


async def eliminar(session: AsyncSession, beneficio_id: uuid.UUID) -> None:
    beneficio = await session.get(Beneficio, beneficio_id)
    if beneficio is None:
        raise ValueError("Beneficio no encontrado")
    await session.delete(beneficio)
