from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.campos import service
from app.modules.campos.schemas import CampoCreateRequest, CampoOut, CampoUpdateRequest

router = APIRouter(prefix="/campos", tags=["Campos"])


@router.get("", response_model=list[CampoOut])
async def listar_campos(
    solo_activos: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("campos.ver")),
) -> list[CampoOut]:
    campos = await service.listar(db, solo_activos)
    return [CampoOut.model_validate(c) for c in campos]


@router.post("", response_model=CampoOut, status_code=status.HTTP_201_CREATED)
async def crear_campo(
    data: CampoCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("campos.editar")),
) -> CampoOut:
    campo = await service.crear(db, data.nombre)
    return CampoOut.model_validate(campo)


@router.put("/{campo_id}", response_model=CampoOut)
async def actualizar_campo(
    campo_id: uuid.UUID,
    data: CampoUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("campos.editar")),
) -> CampoOut:
    try:
        campo = await service.actualizar(db, campo_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return CampoOut.model_validate(campo)
