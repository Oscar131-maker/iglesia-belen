from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.comprobantes import service
from app.modules.comprobantes.schemas import ComprobanteOut, EmitirComprobanteRequest

router = APIRouter(prefix="/comprobantes", tags=["Comprobantes"])


@router.post("", response_model=ComprobanteOut, status_code=status.HTTP_201_CREATED)
async def emitir_comprobante(
    data: EmitirComprobanteRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("comprobantes.emitir")),
) -> ComprobanteOut:
    comprobante = await service.emitir(db, data.persona_id, data.tipo_codigo, data.monto, data.fecha)
    return ComprobanteOut.model_validate(comprobante)


@router.get("/{numero_comprobante}", response_model=ComprobanteOut)
async def obtener_comprobante(
    numero_comprobante: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("comprobantes.ver")),
) -> ComprobanteOut:
    comprobante = await service.obtener_por_numero(db, numero_comprobante)
    if comprobante is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado")
    return ComprobanteOut.model_validate(comprobante)


@router.get("/personas/{persona_id}", response_model=list[ComprobanteOut])
async def listar_comprobantes_persona(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("comprobantes.ver")),
) -> list[ComprobanteOut]:
    comprobantes = await service.listar_por_persona(db, persona_id)
    return [ComprobanteOut.model_validate(c) for c in comprobantes]
