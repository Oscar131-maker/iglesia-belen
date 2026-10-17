from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Tipos del modulo "REGISTRO VARIOS" (pag. 9 del documento). La lista es
# abierta ("etc."), por eso el tipo es un string libre y los campos
# especificos van en `detalle` JSON.
TIPOS_REGISTRO = (
    "bautismo",
    "matrimonio",
    "presentacion_nino",
    "aceptacion",
    "noviazgo",
    "quinceanos",
    "otro",
)


class RegistroVario(Base):
    """Registro de actividad eclesiastica no cubierta por otros modulos
    (pag. 9): bautismos, matrimonios, presentaciones de ninos,
    aceptaciones/reconciliaciones, noviazgos, quinceanos, etc.

    `persona_id`/`persona2_id` enlazan a personas existentes cuando
    corresponde (bautismo=1, matrimonio/noviazgo=2); los datos que no
    corresponden a una persona del sistema (nombres de padres, del nino,
    consejero, invitado_por...) van en `detalle`."""

    __tablename__ = "registros_varios"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tipo: Mapped[str] = mapped_column(String(32), index=True)
    fecha: Mapped[date] = mapped_column(Date)
    persona_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("personas.id"), nullable=True, index=True
    )
    persona2_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("personas.id"), nullable=True
    )
    detalle: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
