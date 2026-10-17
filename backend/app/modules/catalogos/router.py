from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.catalogos import service
from app.modules.catalogos.schemas import (
    CatalogoValorCreateRequest,
    CatalogoValorOut,
    CatalogoValorUpdateRequest,
)

router = APIRouter(prefix="/catalogos", tags=["Catalogos"])


@router.get("/{tipo}", response_model=list[CatalogoValorOut])
async def listar_catalogo(
    tipo: str,
    solo_activos: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("catalogos.ver")),
) -> list[CatalogoValorOut]:
    valores = await service.listar_por_tipo(db, tipo, solo_activos)
    return [CatalogoValorOut.model_validate(v) for v in valores]


@router.post("", response_model=CatalogoValorOut, status_code=status.HTTP_201_CREATED)
async def crear_valor_catalogo(
    data: CatalogoValorCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("catalogos.editar")),
) -> CatalogoValorOut:
    valor = await service.crear(
        db, data.tipo, data.codigo, data.etiqueta, data.orden, data.padre_id
    )
    return CatalogoValorOut.model_validate(valor)


@router.put("/{valor_id}", response_model=CatalogoValorOut)
async def actualizar_valor_catalogo(
    valor_id: uuid.UUID,
    data: CatalogoValorUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("catalogos.editar")),
) -> CatalogoValorOut:
    try:
        valor = await service.actualizar(db, valor_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return CatalogoValorOut.model_validate(valor)
