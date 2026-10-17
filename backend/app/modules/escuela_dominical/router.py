from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.pdf import generar_pdf
from app.core.security import CurrentUser, require_permission
from app.modules.escuela_dominical import service
from app.modules.escuela_dominical.schemas import (
    ActualizarRegistroEDRequest,
    ClaseEDCreateRequest,
    ClaseEDOut,
    RegistrarEDRequest,
    RegistroEDDetalleOut,
    RegistroEDOut,
)

router = APIRouter(prefix="/escuela-dominical", tags=["Escuela Dominical"])


@router.get("/clases", response_model=list[ClaseEDOut])
async def listar_clases(
    solo_activas: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> list[ClaseEDOut]:
    clases = await service.listar_clases(db, solo_activas)
    return [ClaseEDOut.model_validate(c) for c in clases]


@router.post("/clases", response_model=ClaseEDOut, status_code=status.HTTP_201_CREATED)
async def crear_clase(
    data: ClaseEDCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.administrar")),
) -> ClaseEDOut:
    clase = await service.crear_clase(db, data.nombre)
    return ClaseEDOut.model_validate(clase)


@router.post("/registros", response_model=RegistroEDOut, status_code=status.HTTP_201_CREATED)
async def registrar(
    data: RegistrarEDRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.registrar")),
) -> RegistroEDOut:
    try:
        registro = await service.registrar(
            db,
            data.fecha,
            data.tiempo,
            data.clase_id,
            data.persona_id,
            data.nombres_nuevo,
            data.apellidos_nuevo,
            data.capitulos_leidos,
            data.biblia,
            data.personas_evangelizadas,
            data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RegistroEDOut.model_validate(registro)


@router.put("/registros/{registro_id}", response_model=RegistroEDOut)
async def actualizar_registro(
    registro_id: uuid.UUID,
    data: ActualizarRegistroEDRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.registrar")),
) -> RegistroEDOut:
    try:
        registro = await service.actualizar_registro(db, registro_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return RegistroEDOut.model_validate(registro)


@router.delete("/registros/{registro_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_registro(
    registro_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.registrar")),
) -> None:
    try:
        await service.eliminar_registro(db, registro_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/registros", response_model=list[RegistroEDDetalleOut])
async def listar_registros(
    nombre: str | None = None,
    tiempo: str | None = None,
    clase_id: uuid.UUID | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    persona_id: uuid.UUID | None = None,
    limit: int = Query(default=200, le=2000),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> list[RegistroEDDetalleOut]:
    filas = await service.listar_registros(
        db, nombre, tiempo, clase_id, fecha_desde, fecha_hasta, persona_id, limit
    )
    return [RegistroEDDetalleOut(**fila) for fila in filas]


@router.get("/registros/exportar")
async def exportar_registros(
    nombre: str | None = None,
    tiempo: str | None = None,
    clase_id: uuid.UUID | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> Response:
    filas = await service.listar_registros(
        db, nombre, tiempo, clase_id, fecha_desde, fecha_hasta, limit=2000
    )
    contenido = await service.exportar_registros_excel(filas)
    return Response(
        content=contenido,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=escuela_dominical.xlsx"},
    )


@router.get("/reportes/mensual")
async def reporte_mensual(
    anio: int,
    mes: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> list[dict[str, object]]:
    return await service.reporte_mensual(db, anio, mes)


@router.get("/comprobantes/{numero_comprobante}", response_model=RegistroEDDetalleOut)
async def obtener_comprobante(
    numero_comprobante: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> RegistroEDDetalleOut:
    detalle = await service.obtener_comprobante_detalle(db, numero_comprobante)
    if detalle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado")
    return RegistroEDDetalleOut(**detalle)


@router.get("/comprobantes/{numero_comprobante}/pdf")
async def imprimir_comprobante(
    numero_comprobante: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("escuela_dominical.ver")),
) -> Response:
    detalle = await service.obtener_comprobante_detalle(db, numero_comprobante)
    if detalle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado")

    pdf_bytes = generar_pdf(
        f"COMPROBANTE ESCUELA DOMINICAL Nº {numero_comprobante}",
        campos=service.comprobante_campos(detalle),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=comprobante_ed_{numero_comprobante}.pdf"
        },
    )
