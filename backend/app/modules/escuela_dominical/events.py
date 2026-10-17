"""Eventos del modulo Escuela Dominical.

Suscribe el handler sincrono de PersonasFusionadas (M05): reasigna los
registros de ED de la persona origen a la persona destino dentro de la
misma transaccion de fusion.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import DomainEvent, event_bus
from app.modules.escuela_dominical import service


async def _on_personas_fusionadas(session: AsyncSession, event: DomainEvent) -> None:
    await service.reasignar_persona(
        session,
        uuid.UUID(event.payload["origen_id"]),
        uuid.UUID(event.payload["destino_id"]),
    )


def registrar_handlers() -> None:
    event_bus.subscribe("PersonasFusionadas", _on_personas_fusionadas)
