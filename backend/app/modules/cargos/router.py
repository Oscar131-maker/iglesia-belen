from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.cargos import service
from app.modules.cargos.schemas import (
    AsignacionCargoOut,
    AsignarCargoRequest,
    FinalizarCargoRequest,
    TipoCargoCreateRequest,
    TipoCargoOut,
    TipoCargoUpdateRequest,
)

router = APIRouter(prefix="/cargos", tags=["Cargos"])


@router.get("/tipos", response_model=list[TipoCargoOut])
async def listar_tipos_cargo(
    solo_activos: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.ver")),
) -> list[TipoCargoOut]:
    tipos = await service.listar_tipos(db, solo_activos)
    return [TipoCargoOut.model_validate(t) for t in tipos]


@router.post("/tipos", response_model=TipoCargoOut, status_code=status.HTTP_201_CREATED)
async def crear_tipo_cargo(
    data: TipoCargoCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.administrar")),
) -> TipoCargoOut:
    tipo = await service.crear_tipo(db, data.nombre, data.tipo)
    return TipoCargoOut.model_validate(tipo)


@router.put("/tipos/{tipo_cargo_id}", response_model=TipoCargoOut)
async def actualizar_tipo_cargo(
    tipo_cargo_id: uuid.UUID,
    data: TipoCargoUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.administrar")),
) -> TipoCargoOut:
    try:
        tipo = await service.actualizar_tipo(
            db, tipo_cargo_id, data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TipoCargoOut.model_validate(tipo)


@router.get("/personas/{persona_id}", response_model=list[AsignacionCargoOut])
async def listar_cargos_persona(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.ver")),
) -> list[AsignacionCargoOut]:
    asignaciones = await service.listar_por_persona(db, persona_id)
    return [AsignacionCargoOut.model_validate(a) for a in asignaciones]


@router.post("", response_model=AsignacionCargoOut, status_code=status.HTTP_201_CREATED)
async def asignar_cargo(
    data: AsignarCargoRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.asignar")),
) -> AsignacionCargoOut:
    try:
        asignacion = await service.asignar(
            db,
            data.persona_id,
            data.tipo_cargo_id,
            data.fecha_inicio,
            asignacion_especifica=data.asignacion_especifica,
            dependencia=data.dependencia,
            lider_persona_id=data.lider_persona_id,
            observaciones=data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return AsignacionCargoOut.model_validate(asignacion)


@router.post("/{asignacion_id}/finalizar", response_model=AsignacionCargoOut)
async def finalizar_cargo(
    asignacion_id: uuid.UUID,
    data: FinalizarCargoRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("cargos.asignar")),
) -> AsignacionCargoOut:
    try:
        asignacion = await service.finalizar(
            db, asignacion_id, data.fecha_fin, data.motivo_finalizacion
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return AsignacionCargoOut.model_validate(asignacion)
