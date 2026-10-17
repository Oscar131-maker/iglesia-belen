"""Eventos del modulo Cargos.

Suscribe el handler sincrono de RestauracionIniciada: cuando a una persona
se le inicia un proceso de restauracion, sus cargos vigentes se suspenden
(sin cerrarlos) dentro de la misma transaccion."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import DomainEvent, event_bus
from app.modules.cargos import service


class RestauracionIniciada(DomainEvent):
    name = "RestauracionIniciada"


async def _on_restauracion_iniciada(session: AsyncSession, event: DomainEvent) -> None:
    persona_id = uuid.UUID(event.payload["persona_id"])
    await service.suspender_cargos_vigentes(session, persona_id)


def registrar_handlers() -> None:
    event_bus.subscribe(RestauracionIniciada.name, _on_restauracion_iniciada)
