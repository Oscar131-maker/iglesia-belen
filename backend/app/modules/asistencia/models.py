from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Sequence,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Secuencia nativa de PostgreSQL para el numero de comprobante de
# asistencia. Se asigna en el INSERT (server_default), nunca se calcula
# MAX()+1 en Python para evitar colisiones con concurrencia.
numero_comprobante_asistencia_seq = Sequence(
    "asistencia_numero_comprobante_seq", start=1, metadata=Base.metadata
)

# Clasificaciones validas de TipoCulto.clasificacion.
CLASIFICACIONES_CULTO = ("ordinario", "especial", "sociedad", "sesion_negocios")

# Sociedades validas para Culto.sociedad cuando tipo_culto.clasificacion
# es "sociedad" (pagina 5 del documento de requerimientos).
SOCIEDADES_VALIDAS = ("adolescentes", "jovenes", "damas", "caballeros")


class TipoCulto(Base):
    """Catalogo administrable de tipos de culto (M10). `clasificacion`
    determina si cuenta como ordinario, especial, de sociedad o sesion de
    negocios; `cuenta_para_membresia` es configurable porque el documento
    de requerimientos permite que un culto especial cuente para la
    validacion del estado de membresia en casos excepcionales (pag. 5)."""

    __tablename__ = "tipos_culto"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(128), unique=True)
    clasificacion: Mapped[str] = mapped_column(String(32))
    # 0=lunes ... 6=domingo (python date.weekday()); solo informativo para
    # los tipos "ordinario" (validacion blanda, no se fuerza en el INSERT).
    dia_semana_oficial: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cuenta_para_membresia: Mapped[bool] = mapped_column(Boolean, default=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class Culto(Base):
    __tablename__ = "cultos"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    tipo_culto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tipos_culto.id"), index=True)
    # Solo aplica cuando tipo_culto.clasificacion == "sociedad".
    sociedad: Mapped[str | None] = mapped_column(String(32), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class RegistroAsistencia(Base):
    """Un registro de asistencia de una persona a un culto. `numero_comprobante`
    es el numero visible en el comprobante impreso/hipervinculo
    (/asistencia/comprobantes/:numReg). `orden_en_culto` es el numero de
    orden local conforme se va ingresando el registro dentro de ese culto
    (distinto del numero de comprobante, que es global y nunca se reusa)."""

    __tablename__ = "registros_asistencia"
    __table_args__ = (UniqueConstraint("culto_id", "persona_id", name="uq_asistencia_culto_persona"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    culto_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cultos.id"), index=True)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    numero_comprobante: Mapped[int] = mapped_column(
        Integer,
        numero_comprobante_asistencia_seq,
        server_default=numero_comprobante_asistencia_seq.next_value(),
        unique=True,
        index=True,
    )
    orden_en_culto: Mapped[int] = mapped_column(Integer, default=1)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
