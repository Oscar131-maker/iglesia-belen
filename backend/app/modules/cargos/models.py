from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Tipos de cargo segun la tabla de las pags. 3-4 del documento.
TIPOS = (
    "pastoral",
    "diaconia",
    "comisiones",
    "sociedades",
    "maestros",
    "ministerios",
    "equipo_apoyo",
    "personal_contratado",
    "comisiones_especiales",
)


class TipoCargo(Base):
    """Catalogo de cargos eclesiasticos (ej. Pastor, Diacono, Secretario).
    `tipo` agrupa el cargo en la clasificacion del documento (pastoral,
    diaconia, comisiones, sociedades, maestros, ministerios...)."""

    __tablename__ = "tipos_cargo"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(128), unique=True)
    tipo: Mapped[str] = mapped_column(String(32), default="otro")
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class AsignacionCargo(Base):
    """Periodo en el que una persona ocupa un cargo. `fecha_fin` nula
    significa que el cargo esta vigente. La suspension por restauracion
    (RestauracionIniciada, ver M05) marca `suspendido=True` sin cerrar el
    periodo, para poder reactivarlo sin perder el historico."""

    __tablename__ = "asignaciones_cargo"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    tipo_cargo_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tipos_cargo.id"))
    # Campos de la ficha de cargo (pag. 3)
    asignacion_especifica: Mapped[str | None] = mapped_column(String(128), nullable=True)
    dependencia: Mapped[str | None] = mapped_column(String(128), nullable=True)
    lider_persona_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("personas.id"), nullable=True
    )
    fecha_inicio: Mapped[date] = mapped_column(Date)
    fecha_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    # fin_periodo / renuncia / fallecimiento (pag. 3)
    motivo_finalizacion: Mapped[str | None] = mapped_column(String(32), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    suspendido: Mapped[bool] = mapped_column(Boolean, default=False)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
