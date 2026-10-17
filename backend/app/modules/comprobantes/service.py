"""Interfaz publica del modulo Comprobantes / Numeracion (M11).

Usa SEQUENCE nativa de PostgreSQL propia (independiente de M10), asignada
en el INSERT. Nunca calcular MAX()+1 en Python.
"""

from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.comprobantes.models import Comprobante


async def emitir(
    session: AsyncSession,
    persona_id: uuid.UUID,
    tipo_codigo: str,
    monto: Decimal,
    fecha: date,
) -> Comprobante:
    comprobante = Comprobante(persona_id=persona_id, tipo_codigo=tipo_codigo, monto=monto, fecha=fecha)
    session.add(comprobante)
    await session.flush()
    return comprobante


async def obtener_por_numero(session: AsyncSession, numero_comprobante: int) -> Comprobante | None:
    stmt = select(Comprobante).where(Comprobante.numero_comprobante == numero_comprobante)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def listar_por_persona(session: AsyncSession, persona_id: uuid.UUID) -> list[Comprobante]:
    stmt = (
        select(Comprobante)
        .where(Comprobante.persona_id == persona_id)
        .order_by(Comprobante.fecha.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def reasignar_persona(
    session: AsyncSession, persona_origen_id: uuid.UUID, persona_destino_id: uuid.UUID
) -> None:
    """Reasigna los comprobantes de persona_origen a persona_destino.
    Invocado por el handler sincrono de PersonasFusionadas dentro de la
    misma transaccion de fusion."""
    stmt = select(Comprobante).where(Comprobante.persona_id == persona_origen_id)
    result = await session.execute(stmt)
    for comprobante in result.scalars():
        comprobante.persona_id = persona_destino_id
