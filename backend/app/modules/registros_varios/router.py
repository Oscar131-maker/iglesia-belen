from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.registros_varios import service
from app.modules.registros_varios.models import TIPOS_REGISTRO
from app.modules.registros_varios.schemas import (
    RegistroVarioCreate,
    RegistroVarioDetalleOut,
    RegistroVarioUpdate,
)

router = APIRouter(prefix="/registros-varios", tags=["Registros Varios"])


@router.get("/tipos", response_model=list[str])
async def listar_tipos(
    _user: CurrentUser = Depends(require_permission("registros.ver")),
) -> list[str]:
    return list(TIPOS_REGISTRO)


@router.post(
    "", response_model=RegistroVarioDetalleOut, status_code=status.HTTP_201_CREATED
)
async def crear_registro(
    data: RegistroVarioCreate,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("registros.editar")),
) -> RegistroVarioDetalleOut:
    try:
        registro = await service.crear(
            db,
            data.tipo,
            data.fecha,
            data.persona_id,
            data.persona2_id,
            data.detalle,
            data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RegistroVarioDetalleOut.model_validate(registro)


@router.get("", response_model=list[RegistroVarioDetalleOut])
async def listar_registros(
    tipo: str | None = None,
    persona_id: uuid.UUID | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    limit: int = Query(default=200, le=2000),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("registros.ver")),
) -> list[RegistroVarioDetalleOut]:
    filas = await service.listar(db, tipo, persona_id, fecha_desde, fecha_hasta, limit)
    return [RegistroVarioDetalleOut(**fila) for fila in filas]


@router.put("/{registro_id}", response_model=RegistroVarioDetalleOut)
async def actualizar_registro(
    registro_id: uuid.UUID,
    data: RegistroVarioUpdate,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("registros.editar")),
) -> RegistroVarioDetalleOut:
    try:
        registro = await service.actualizar(
            db,
            registro_id,
            fecha=data.fecha,
            persona_id=data.persona_id,
            persona2_id=data.persona2_id,
            detalle=data.detalle,
            observaciones=data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return RegistroVarioDetalleOut.model_validate(registro)


@router.delete("/{registro_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_registro(
    registro_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("registros.editar")),
) -> None:
    try:
        await service.eliminar(db, registro_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
