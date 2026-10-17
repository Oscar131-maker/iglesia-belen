"""Worker Celery que drena la tabla eventos_outbox con reintentos."""

from __future__ import annotations

import asyncio
from datetime import datetime

from sqlalchemy import select

from app.core.celery_app import celery_app
from app.core.db import AsyncSessionLocal
from app.core.outbox import EventoOutbox

MAX_INTENTOS = 5

# tipo_evento -> handler(payload)
_HANDLERS: dict[str, str] = {
    "AsistenciaRegistrada": "app.modules.membresia.tasks.recalcular_estado",
}


async def _procesar_pendientes_async() -> None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(EventoOutbox)
            .where(EventoOutbox.procesado_en.is_(None))
            .where(EventoOutbox.intentos < MAX_INTENTOS)
            .order_by(EventoOutbox.creado_en)
            .limit(100)
        )
        pendientes = result.scalars().all()

        for evento in pendientes:
            try:
                handler_path = _HANDLERS.get(evento.tipo_evento)
                if handler_path:
                    celery_app.send_task(handler_path, kwargs=evento.payload)
                evento.procesado_en = datetime.utcnow()
            except Exception as exc:  # noqa: BLE001
                evento.intentos += 1
                evento.ultimo_error = str(exc)

        await session.commit()


@celery_app.task(name="app.core.outbox_worker.procesar_pendientes")
def procesar_pendientes() -> None:
    asyncio.run(_procesar_pendientes_async())
