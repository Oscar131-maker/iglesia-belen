"""Interfaz publica del modulo Campos (M16).

El scope de campo (filtrar automaticamente por el campo del usuario
autenticado) vive en app.core.scope y se activa registrando los modelos
afectados con `register_scoped_model` (ver app.main).
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.campos.models import Campo


async def listar(session: AsyncSession, solo_activos: bool = True) -> list[Campo]:
    stmt = select(Campo)
    if solo_activos:
        stmt = stmt.where(Campo.activo.is_(True))
    stmt = stmt.order_by(Campo.nombre)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def crear(session: AsyncSession, nombre: str) -> Campo:
    campo = Campo(nombre=nombre)
    session.add(campo)
    await session.flush()
    return campo


async def actualizar(session: AsyncSession, campo_id: uuid.UUID, cambios: dict[str, Any]) -> Campo:
    campo = await session.get(Campo, campo_id)
    if campo is None:
        raise ValueError("Campo no encontrado")

    for atributo, nuevo_valor in cambios.items():
        if nuevo_valor is not None:
            setattr(campo, atributo, nuevo_valor)

    return campo
