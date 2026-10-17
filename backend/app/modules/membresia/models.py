from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class RegistroMembresia(Base):
    """Estado de membresia vigente de una persona (M13). Uno por persona
    marcada como miembro (M05). `estado` usa los valores de
    app.modules.membresia.motor.EstadoMembresia."""

    __tablename__ = "registros_membresia"

    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), primary_key=True)
    estado: Mapped[str] = mapped_column(String(32), default="activo")
    # constante / regular / inconstante / irregular / ausente (pag. 4)
    categoria: Mapped[str | None] = mapped_column(String(32), nullable=True)
    porcentaje_asistencia: Mapped[int | None] = mapped_column(Integer, nullable=True)
    inasistencias_consecutivas: Mapped[int] = mapped_column(Integer, default=0)
    en_proceso_disciplinario: Mapped[bool] = mapped_column(Boolean, default=False)
    en_restauracion: Mapped[bool] = mapped_column(Boolean, default=False)
    # Baja: motivo segun reglamento (catalogo "motivo_baja")
    motivo_baja: Mapped[str | None] = mapped_column(String(128), nullable=True)
    fecha_baja: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Restauracion: periodo del proceso y fecha en que se restaura (pag. 4)
    inicio_restauracion: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_restauracion: Mapped[date | None] = mapped_column(Date, nullable=True)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )


class HistorialEstadoMembresia(Base):
    """Bitacora de cambios de estado, independiente de audit_log (M04)
    porque aqui interesa especificamente la transicion de estados de
    membresia para reportes (M18)."""

    __tablename__ = "historial_estado_membresia"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    estado_anterior: Mapped[str] = mapped_column(String(32))
    estado_nuevo: Mapped[str] = mapped_column(String(32))
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
