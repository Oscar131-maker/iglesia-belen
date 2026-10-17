from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, Sequence, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Secuencia independiente de la de asistencia: cada tipo de comprobante
# numera su propio correlativo, asignado en el INSERT.
numero_comprobante_financiero_seq = Sequence(
    "comprobante_financiero_numero_seq", start=1, metadata=Base.metadata
)


class Comprobante(Base):
    """Comprobante financiero (ofrenda, diezmo, donacion especial) emitido a
    una persona. `numero_comprobante` es el correlativo impreso."""

    __tablename__ = "comprobantes_financieros"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    # codigo de app.modules.catalogos (tipo="tipo_comprobante", ej. diezmo,
    # ofrenda, donacion_especial)
    tipo_codigo: Mapped[str] = mapped_column(String(64))
    monto: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    fecha: Mapped[date] = mapped_column(Date)
    numero_comprobante: Mapped[int] = mapped_column(
        Integer,
        numero_comprobante_financiero_seq,
        server_default=numero_comprobante_financiero_seq.next_value(),
        unique=True,
        index=True,
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
