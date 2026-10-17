from __future__ import annotations

from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.reportes import service

router = APIRouter(prefix="/reportes", tags=["Reportes"])


@router.get("/dashboard")
async def dashboard(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Agregados del panel principal (pag. 10 del documento)."""
    return await service.dashboard(db)


@router.get("/asistencia-membresia")
async def asistencia_membresia_mes(
    anio: int,
    mes: int = Query(ge=1, le=12),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Matriz hermano x culto del mes seleccionado, con dias justificados
    y porcentaje de cumplimiento (reporte ilustrativo de pag. 8/12)."""
    return await service.asistencia_membresia_mes(db, anio, mes)


@router.get("/asistencia-membresia-anual")
async def asistencia_membresia_anual(
    anio: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Matriz hermano x mes del anio (pag. 12)."""
    return await service.asistencia_membresia_anual(db, anio)


@router.get("/asistencia-liderazgo")
async def asistencia_liderazgo(
    anio: int,
    mes: int = Query(ge=1, le=12),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Cumplimiento de asistencia del liderazgo por mes (pag. 13),
    ordenado de mayor a menor."""
    return await service.asistencia_liderazgo(db, anio, mes)


@router.get("/alertas")
async def alertas(
    semanas: int = Query(default=4, ge=1, le=52),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Miembros sin asistencia en las ultimas N semanas (pag. 11).
    Herramienta de seguimiento pastoral, no cambia estados."""
    return await service.alertas_ausencias(db, semanas)


@router.get("/membresia")
async def membresia_resumen(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Breakdowns de membresia: estado, sexo, sociedad, barrio, anio de
    ingreso (lista de reportes de pag. 10)."""
    return await service.membresia_resumen(db)


@router.get("/visitantes")
async def visitantes(
    desde: date,
    hasta: date,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("reportes.ver")),
) -> dict[str, Any]:
    """Visitantes del periodo: nuevos, recurrentes y convertidos a
    miembros (pag. 10)."""
    return await service.visitantes_reporte(db, desde, hasta)
