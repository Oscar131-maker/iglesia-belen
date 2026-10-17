from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ComprobanteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    persona_id: uuid.UUID
    tipo_codigo: str
    monto: Decimal
    fecha: date
    numero_comprobante: int
    creado_en: datetime


class EmitirComprobanteRequest(BaseModel):
    persona_id: uuid.UUID
    tipo_codigo: str
    monto: Decimal
    fecha: date
