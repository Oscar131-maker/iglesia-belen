from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.parametros import service
from app.modules.parametros.schemas import ParametroOut, ParametroUpdateRequest

router = APIRouter(prefix="/parametros", tags=["Parametros"])


@router.get("", response_model=list[ParametroOut])
async def listar_parametros(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("parametros.ver")),
) -> list[ParametroOut]:
    parametros = await service.listar(db)
    return [ParametroOut.model_validate(p) for p in parametros]


@router.get("/{clave}")
async def obtener_parametro(
    clave: str,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("parametros.ver")),
) -> dict[str, object]:
    valor = await service.get(db, clave)
    if valor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parametro no encontrado")
    return {"clave": clave, "valor": valor}


@router.put("/{clave}", response_model=ParametroOut)
async def actualizar_parametro(
    clave: str,
    data: ParametroUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("parametros.editar")),
) -> ParametroOut:
    try:
        parametro = await service.actualizar(db, clave, data.valor, data.descripcion)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return ParametroOut.model_validate(parametro)
