from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class BeneficioCreate(BaseModel):
    persona_id: uuid.UUID
    categoria: str
    tipo: str
    porcentaje: Decimal | None = None
    monto_total: Decimal | None = None
    beneficiarios: str | None = None
    fecha_inicio: date
    observaciones: str | None = None


class BeneficioUpdate(BaseModel):
    porcentaje: Decimal | None = None
    monto_total: Decimal | None = None
    beneficiarios: str | None = None
    fecha_fin: date | None = None
    activo: bool | None = None
    observaciones: str | None = None


class BeneficioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    persona_id: uuid.UUID
    categoria: str
    tipo: str
    porcentaje: Decimal | None
    monto_total: Decimal | None
    beneficiarios: str | None
    fecha_inicio: date
    fecha_fin: date | None
    activo: bool
    observaciones: str | None
    creado_en: datetime


class BeneficioDetalleOut(BeneficioOut):
    persona_nombre: str | None = None
