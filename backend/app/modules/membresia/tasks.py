"""Tareas Celery del motor de membresia (M13).

recalcular_estado: disparada por la outbox tras AsistenciaRegistrada.
recalcular_todos: disparada por Celery Beat a las 02:00 America/Managua.
"""

from __future__ import annotations

import asyncio
import uuid

from app.core.celery_app import celery_app
from app.core.db import AsyncSessionLocal
from app.modules.membresia import service


async def _recalcular_estado_async(miembro_ids: list[str]) -> None:
    async with AsyncSessionLocal() as session:
        for miembro_id in miembro_ids:
            await service.recalcular_estado_persona(session, uuid.UUID(miembro_id))
        await session.commit()


async def _recalcular_todos_async() -> None:
    async with AsyncSessionLocal() as session:
        persona_ids = await service.listar_persona_ids_miembros(session)
        for persona_id in persona_ids:
            await service.recalcular_estado_persona(session, persona_id)
        await session.commit()


@celery_app.task(name="app.modules.membresia.tasks.recalcular_estado")
def recalcular_estado(miembro_ids: list[str]) -> None:
    asyncio.run(_recalcular_estado_async(miembro_ids))


@celery_app.task(name="app.modules.membresia.tasks.recalcular_todos")
def recalcular_todos() -> None:
    asyncio.run(_recalcular_todos_async())
