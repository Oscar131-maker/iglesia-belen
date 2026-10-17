from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Categorias y tipos del apartado "Beneficios" del perfil (pag. 4).
CATEGORIAS_BENEFICIO = ("ayuda_economica", "colegio", "otro")
TIPOS_BENEFICIO = (
    "ofrenda_vitalicia",
    "ofrenda_ancianos",
    "enfermedad_cronica",
    "beca",
    "rebaja",
    "otro",
)


class Beneficio(Base):
    """Beneficio otorgado a una persona (pag. 4): ayuda economica fija
    (ofrenda vitalicia, ofrenda a ancianos, enfermedad cronica) o beneficio
    de colegio (beca/rebaja con porcentaje, monto total y beneficiarios)."""

    __tablename__ = "beneficios"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    categoria: Mapped[str] = mapped_column(String(32))
    tipo: Mapped[str] = mapped_column(String(64))
    porcentaje: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    monto_total: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    # Hijos/nietos que reciben la beca/rebaja (pag. 4).
    beneficiarios: Mapped[str | None] = mapped_column(String(255), nullable=True)
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
