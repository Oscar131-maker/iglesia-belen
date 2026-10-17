from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Justificacion(Base):
    """Justificacion de ausencias a cultos regulares (pag. 7): el hermano
    notifica por correspondencia/whatsapp/verbalmente un rango de fechas
    que queda cubierto. Los dias cubiertos cuentan como asistidos para la
    validacion del estado de membresia y de voz y voto."""

    __tablename__ = "justificaciones"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    fecha_notificacion: Mapped[date] = mapped_column(Date)
    fecha_desde: Mapped[date] = mapped_column(Date)
    fecha_hasta: Mapped[date] = mapped_column(Date)
    # Codigo del catalogo "motivo_justificacion" (estudio, trabajo,
    # enfermedad, distancia, viaje, otros)
    motivo: Mapped[str] = mapped_column(String(64))
    comentarios: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
