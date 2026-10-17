"""Bus de eventos de dominio interno.

Dos tipos de handler:
- Sincronos: se ejecutan dentro de la misma transaccion del caller.
- Asincronos: se persisten en la tabla outbox (ver app.core.outbox) y un
  worker Celery los procesa fuera de banda con reintentos.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

SyncHandler = Callable[["AsyncSession", "DomainEvent"], Awaitable[None]]


@dataclass(frozen=True)
class DomainEvent:
    name: ClassVar[str]
    payload: dict[str, Any] = field(default_factory=dict)


class EventBus:
    def __init__(self) -> None:
        self._sync_handlers: dict[str, list[SyncHandler]] = defaultdict(list)

    def subscribe(self, event_name: str, handler: SyncHandler) -> None:
        self._sync_handlers[event_name].append(handler)

    async def publish_sync(self, session: AsyncSession, event: DomainEvent) -> None:
        """Ejecuta handlers sincronos dentro de la transaccion actual,
        pasandoles la misma sesion que origino el evento."""
        for handler in self._sync_handlers.get(event.name, []):
            await handler(session, event)


event_bus = EventBus()
