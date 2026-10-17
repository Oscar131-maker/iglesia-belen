"""Interfaz publica del modulo Catalogos (M03)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.catalogos.models import CatalogoValor


async def listar_por_tipo(
    session: AsyncSession, tipo: str, solo_activos: bool = True
) -> list[CatalogoValor]:
    stmt = select(CatalogoValor).where(CatalogoValor.tipo == tipo)
    if solo_activos:
        stmt = stmt.where(CatalogoValor.activo.is_(True))
    stmt = stmt.order_by(CatalogoValor.orden, CatalogoValor.etiqueta)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def crear(
    session: AsyncSession,
    tipo: str,
    codigo: str,
    etiqueta: str,
    orden: int = 0,
    padre_id: uuid.UUID | None = None,
) -> CatalogoValor:
    valor = CatalogoValor(tipo=tipo, codigo=codigo, etiqueta=etiqueta, orden=orden, padre_id=padre_id)
    session.add(valor)
    await session.flush()
    return valor


async def actualizar(session: AsyncSession, valor_id: uuid.UUID, cambios: dict[str, Any]) -> CatalogoValor:
    valor = await session.get(CatalogoValor, valor_id)
    if valor is None:
        raise ValueError("Valor de catalogo no encontrado")

    for campo, nuevo_valor in cambios.items():
        if nuevo_valor is not None:
            setattr(valor, campo, nuevo_valor)

    return valor
