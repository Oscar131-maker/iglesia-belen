from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class SesionVozVoto(Base):
    """Sesion de asamblea/junta donde se determina quienes tienen voz y
    voto. Una vez cerrada, `resultado` es inmutable (ver service.cerrar)."""

    __tablename__ = "sesiones_voz_voto"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    fecha: Mapped[date] = mapped_column(Date)
    descripcion: Mapped[str] = mapped_column(String(255))
    cerrada: Mapped[bool] = mapped_column(Boolean, default=False)
    # Snapshot congelado al cerrar: {"elegibles": [...persona_id...], "total": N}
    resultado: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    cerrada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
