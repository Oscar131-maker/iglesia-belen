from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class TrabajoExportacion(Base):
    """Job asincrono de exportacion (M19). Si el reporte supera 2000 filas,
    el endpoint responde 202 Accepted con este job_id y el frontend hace
    polling a GET /jobs/{id} hasta que `estado` sea "completado" o "error"."""

    __tablename__ = "trabajos_exportacion"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    reporte: Mapped[str] = mapped_column(String(128))
    formato: Mapped[str] = mapped_column(String(8))
    estado: Mapped[str] = mapped_column(String(16), default="pendiente")
    archivo_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    error: Mapped[str | None] = mapped_column(String(512), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    completado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
