from __future__ import annotations

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Campo(Base):
    """Campo eclesiastico / zona geografica (M16). Los usuarios con scope de
    campo solo ven datos de su campo asignado (ver app.core.scope)."""

    __tablename__ = "campos"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(128), unique=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
