from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Parametro(Base):
    """Parametro de configuracion del sistema (M02).

    `valor` es JSONB para admitir cualquier tipo (numero, texto, booleano,
    lista, objeto). Cada clave se valida con un modelo Pydantic especifico
    registrado en schemas.PARAMETRO_SCHEMAS.
    """

    __tablename__ = "parametros"

    clave: Mapped[str] = mapped_column(String(128), primary_key=True)
    valor: Mapped[dict[str, Any]] = mapped_column(JSON)
    descripcion: Mapped[str] = mapped_column(String(255), default="")
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )
