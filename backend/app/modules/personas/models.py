from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Index, Integer, Sequence, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base

# Secuencia nativa para el codigo unico de miembro (pag. 2 del documento:
# "Codigo unico de miembro (asignacion automatica)"). Se asigna en el
# service solo cuando la persona es/pasa a ser miembro; las visitas no
# llevan codigo.
miembro_codigo_seq = Sequence("miembro_codigo_seq", start=1, metadata=Base.metadata)


class Persona(Base):
    __tablename__ = "personas"
    __table_args__ = (
        Index(
            "ix_personas_nombre_normalizado_trgm",
            "nombre_normalizado",
            postgresql_using="gin",
            postgresql_ops={"nombre_normalizado": "gin_trgm_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # --- Identidad (pag. 2) ---
    codigo_miembro: Mapped[int | None] = mapped_column(Integer, unique=True, nullable=True)
    nombres: Mapped[str] = mapped_column(String(255))
    apellidos: Mapped[str] = mapped_column(String(255))
    nombre_corto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # columna generada/normalizada (sin tildes, minusculas) via trigger o
    # computada en Alembic con `unaccent(lower(nombres || ' ' || apellidos))`
    nombre_normalizado: Mapped[str] = mapped_column(String(510))
    cedula: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fecha_nacimiento: Mapped[date | None] = mapped_column(Date, nullable=True)
    sexo: Mapped[str | None] = mapped_column(String(16), nullable=True)  # varon/mujer
    estado_civil: Mapped[str | None] = mapped_column(String(32), nullable=True)
    nacionalidad: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telefono: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    direccion: Mapped[str | None] = mapped_column(String(500), nullable=True)
    barrio: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # "dentro"/"fuera" del barrio (afecta cultos requeridos para voz y voto)
    area: Mapped[str | None] = mapped_column(String(16), nullable=True)
    municipio: Mapped[str | None] = mapped_column(String(128), nullable=True)
    departamento: Mapped[str | None] = mapped_column(String(128), nullable=True)
    foto_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # Codigos del catalogo "don_espiritual" (eleccion multiple, pag. 3)
    dones: Mapped[list[str]] = mapped_column(JSON, default=list)

    # --- Informacion eclesiastica (pag. 2) ---
    forma_ingreso: Mapped[str | None] = mapped_column(String(32), nullable=True)
    fecha_ingreso: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_conversion: Mapped[date | None] = mapped_column(Date, nullable=True)
    fecha_bautismo: Mapped[date | None] = mapped_column(Date, nullable=True)
    iglesia_bautismo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    iglesia_procedencia: Mapped[str | None] = mapped_column(String(255), nullable=True)
    observaciones: Mapped[str | None] = mapped_column(String(500), nullable=True)

    es_miembro: Mapped[bool] = mapped_column(Boolean, default=False)
    fusionada_en_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    # Campo eclesiastico (M16) al que pertenece la persona. Se usa para el
    # scope de datos cuando el usuario autenticado tiene un campo asignado.
    campo_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("campos.id"), nullable=True, index=True
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class VinculoFamiliar(Base):
    """Vinculo familiar entre dos personas (pag. 2: grupo familiar dentro
    de la iglesia). `parentesco` es un codigo del catalogo "parentesco"
    (papa, mama, conyuge, hijo, abuelo, nieto, hermano, sobrino, primo...)."""

    __tablename__ = "vinculos_familiares"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    persona_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    familiar_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("personas.id"), index=True)
    parentesco: Mapped[str] = mapped_column(String(32))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
