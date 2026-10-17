"""Tabla outbox para eventos asincronos.

Un evento se inserta en `eventos_outbox` dentro de la misma transaccion que
el cambio de negocio que lo origina. Un worker Celery hace polling (o usa
NOTIFY/LISTEN) y publica cada evento, marcandolo como procesado. Si el
worker falla, el evento permanece pendiente y se reintenta.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class EventoOutbox(Base):
    __tablename__ = "eventos_outbox"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tipo_evento: Mapped[str] = mapped_column(String(128), index=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    procesado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    intentos: Mapped[int] = mapped_column(default=0)
    ultimo_error: Mapped[str | None] = mapped_column(nullable=True)


async def encolar_evento(session: AsyncSession, tipo_evento: str, payload: dict[str, Any]) -> None:
    """Inserta un evento en la outbox. Debe llamarse dentro de la misma
    transaccion que el cambio de negocio asociado."""
    session.add(EventoOutbox(tipo_evento=tipo_evento, payload=payload))
