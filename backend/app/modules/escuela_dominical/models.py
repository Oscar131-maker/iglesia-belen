from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Sequence, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Secuencia independiente de la de asistencia general (M10): la Escuela
# Dominical se acumula aparte y no debe tener relacion con el registro de
# asistencia de la membresia (pagina 6 del documento de requerimientos).
numero_comprobante_ed_seq = Sequence("ed_numero_comprobante_seq", start=1, metadata=Base.metadata)

TIEMPOS_ED = ("8AM", "9:30AM", "UNIDA")


class ClaseEscuelaDominical(Base):
    """Catalogo administrable de clases de ED (pag. 6-7): Ninos,
    Intermedios, Adolescentes, Jovenes Menores/Mayores, Senoras 1-4,
    Caballeros 1-4, Discipulado, Prebautismo, Liderazgo, Evangelismo,
    Clase Especial, Clase Unida 8am/9:30am/ED, Estudio de Maestro,
    Celebracion, Despedida de Ano. Se crea via API, no hardcoded, para que
    la iglesia pueda ajustarla (pag. 10)."""

    __tablename__ = "clases_escuela_dominical"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    nombre: Mapped[str] = mapped_column(String(128), unique=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class RegistroEscuelaDominical(Base):
    """Comprobante de asistencia a una clase de Escuela Dominical. Lleva su
    propia numeracion consecutiva (M10 bis), independiente de la de
    cultos regulares."""

    __tablename__ = "registros_escuela_dominical"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    fecha: Mapped[date] = mapped_column(Date, index=True)
    tiempo: Mapped[str] = mapped_column(String(16))
    clase_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clases_escuela_dominical.id"), index=True
    )
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    numero_comprobante: Mapped[int] = mapped_column(
        Integer,
        numero_comprobante_ed_seq,
        server_default=numero_comprobante_ed_seq.next_value(),
        unique=True,
        index=True,
    )
    orden_en_sesion: Mapped[int] = mapped_column(Integer, default=1)
    capitulos_leidos: Mapped[int] = mapped_column(Integer, default=0)
    biblia: Mapped[bool] = mapped_column(Boolean, default=False)
    personas_evangelizadas: Mapped[int] = mapped_column(Integer, default=0)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
