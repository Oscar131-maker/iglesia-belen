from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.justificaciones import service
from app.modules.justificaciones.schemas import (
    JustificacionCreateRequest,
    JustificacionOut,
)

router = APIRouter(prefix="/justificaciones", tags=["Justificaciones"])


@router.get("", response_model=list[JustificacionOut])
async def listar_justificaciones(
    persona_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("justificaciones.ver")),
) -> list[JustificacionOut]:
    items = await service.listar(db, persona_id)
    return [JustificacionOut.model_validate(j) for j in items]


@router.post("", response_model=JustificacionOut, status_code=status.HTTP_201_CREATED)
async def crear_justificacion(
    data: JustificacionCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("justificaciones.editar")),
) -> JustificacionOut:
    justificacion = await service.crear(
        db,
        data.persona_id,
        data.fecha_notificacion,
        data.fecha_desde,
        data.fecha_hasta,
        data.motivo,
        data.comentarios,
    )
    return JustificacionOut.model_validate(justificacion)


@router.delete("/{justificacion_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_justificacion(
    justificacion_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("justificaciones.editar")),
) -> None:
    try:
        await service.eliminar(db, justificacion_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
