from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.beneficios import service
from app.modules.beneficios.models import CATEGORIAS_BENEFICIO, TIPOS_BENEFICIO
from app.modules.beneficios.schemas import (
    BeneficioCreate,
    BeneficioDetalleOut,
    BeneficioUpdate,
)

router = APIRouter(prefix="/beneficios", tags=["Beneficios"])


@router.get("/opciones")
async def opciones(
    _user: CurrentUser = Depends(require_permission("beneficios.ver")),
) -> dict[str, list[str]]:
    return {"categorias": list(CATEGORIAS_BENEFICIO), "tipos": list(TIPOS_BENEFICIO)}


@router.post("", response_model=BeneficioDetalleOut, status_code=status.HTTP_201_CREATED)
async def crear_beneficio(
    data: BeneficioCreate,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("beneficios.editar")),
) -> BeneficioDetalleOut:
    try:
        beneficio = await service.crear(
            db,
            data.persona_id,
            data.categoria,
            data.tipo,
            data.fecha_inicio,
            data.porcentaje,
            data.monto_total,
            data.beneficiarios,
            data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return BeneficioDetalleOut.model_validate(beneficio)


@router.get("", response_model=list[BeneficioDetalleOut])
async def listar_beneficios(
    persona_id: uuid.UUID | None = None,
    categoria: str | None = None,
    solo_activos: bool = False,
    limit: int = Query(default=200, le=2000),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("beneficios.ver")),
) -> list[BeneficioDetalleOut]:
    filas = await service.listar(db, persona_id, categoria, solo_activos, limit)
    return [BeneficioDetalleOut(**fila) for fila in filas]


@router.put("/{beneficio_id}", response_model=BeneficioDetalleOut)
async def actualizar_beneficio(
    beneficio_id: uuid.UUID,
    data: BeneficioUpdate,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("beneficios.editar")),
) -> BeneficioDetalleOut:
    try:
        beneficio = await service.actualizar(
            db,
            beneficio_id,
            porcentaje=data.porcentaje,
            monto_total=data.monto_total,
            beneficiarios=data.beneficiarios,
            fecha_fin=data.fecha_fin,
            activo=data.activo,
            observaciones=data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return BeneficioDetalleOut.model_validate(beneficio)


@router.delete("/{beneficio_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_beneficio(
    beneficio_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("beneficios.editar")),
) -> None:
    try:
        await service.eliminar(db, beneficio_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
