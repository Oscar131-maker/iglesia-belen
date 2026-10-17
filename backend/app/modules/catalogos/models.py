from __future__ import annotations

import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class CatalogoValor(Base):
    """Valor de un catalogo generico (M03): tipos de culto, campos
    eclesiasticos, motivos de baja, cargos, etc. `tipo` agrupa los valores
    (ej. "tipo_culto", "motivo_baja") y `codigo` es el identificador estable
    usado por el resto de modulos (nunca se debe reusar tras eliminarse)."""

    __tablename__ = "catalogo_valores"
    __table_args__ = (UniqueConstraint("tipo", "codigo", name="uq_catalogo_tipo_codigo"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tipo: Mapped[str] = mapped_column(String(64), index=True)
    codigo: Mapped[str] = mapped_column(String(64))
    etiqueta: Mapped[str] = mapped_column(String(255))
    orden: Mapped[int] = mapped_column(Integer, default=0)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    padre_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("catalogo_valores.id"), nullable=True
    )
