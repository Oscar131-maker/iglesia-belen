from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.voz_voto import service
from app.modules.voz_voto.schemas import CrearSesionRequest, SesionVozVotoOut

router = APIRouter(prefix="/sesiones", tags=["Voz y Voto"])


@router.post("", response_model=SesionVozVotoOut, status_code=status.HTTP_201_CREATED)
async def crear_sesion(
    data: CrearSesionRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("voz_voto.administrar")),
) -> SesionVozVotoOut:
    sesion = await service.crear_sesion(db, data.fecha, data.descripcion)
    return SesionVozVotoOut.model_validate(sesion)


@router.get("", response_model=list[SesionVozVotoOut])
async def listar_sesiones(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("voz_voto.ver")),
) -> list[SesionVozVotoOut]:
    sesiones = await service.listar(db)
    return [SesionVozVotoOut.model_validate(s) for s in sesiones]


@router.get("/{sesion_id}/evaluacion")
async def evaluar_sesion(
    sesion_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("voz_voto.ver")),
) -> dict[str, Any]:
    """Evaluacion por hermano: para sesiones cerradas devuelve el
    resultado congelado; para abiertas, una vista previa en vivo."""
    sesion = await service.obtener(db, sesion_id)
    if sesion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesion no encontrada")
    if sesion.cerrada and isinstance(sesion.resultado, dict):
        return sesion.resultado
    evaluacion = await service.evaluar(db, sesion.fecha)
    mes_desde, _ = service._mes_anterior(sesion.fecha)
    return {
        "evaluacion": evaluacion,
        "total_evaluados": len(evaluacion),
        "total": sum(1 for e in evaluacion if e["tiene_voz_voto"]),
        "mes_evaluado": f"{mes_desde.year}-{mes_desde.month:02d}",
    }


@router.get("/{sesion_id}", response_model=SesionVozVotoOut)
async def obtener_sesion(
    sesion_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("voz_voto.ver")),
) -> SesionVozVotoOut:
    sesion = await service.obtener(db, sesion_id)
    if sesion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sesion no encontrada")
    return SesionVozVotoOut.model_validate(sesion)


@router.post("/{sesion_id}/cerrar", response_model=SesionVozVotoOut)
async def cerrar_sesion(
    sesion_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("voz_voto.administrar")),
) -> SesionVozVotoOut:
    try:
        sesion = await service.cerrar(db, sesion_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return SesionVozVotoOut.model_validate(sesion)
