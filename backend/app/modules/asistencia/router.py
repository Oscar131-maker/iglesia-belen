from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.pdf import generar_pdf
from app.core.security import CurrentUser, require_permission
from app.modules.asistencia import service
from app.modules.asistencia.schemas import (
    ActualizarRegistroRequest,
    CultoCreateRequest,
    CultoListaItemOut,
    CultoOut,
    CultoUpdateRequest,
    NombreUnicoOut,
    RegistrarAsistenciaRequest,
    RegistroAsistenciaDetalleOut,
    RegistroAsistenciaOut,
    TipoCultoCreateRequest,
    TipoCultoOut,
    TipoCultoUpdateRequest,
)

router = APIRouter(prefix="/asistencia", tags=["Asistencia"])


def _culto_out(culto: object) -> CultoOut:
    salida = CultoOut.model_validate(culto)
    salida.dia_semana = service.nombre_dia_semana(salida.fecha)
    return salida


# ---------------------------------------------------------------------------
# Tipos de culto
# ---------------------------------------------------------------------------


@router.get("/tipos-culto", response_model=list[TipoCultoOut])
async def listar_tipos_culto(
    solo_activos: bool = True,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> list[TipoCultoOut]:
    tipos = await service.listar_tipos_culto(db, solo_activos)
    return [TipoCultoOut.model_validate(t) for t in tipos]


@router.post("/tipos-culto", response_model=TipoCultoOut, status_code=status.HTTP_201_CREATED)
async def crear_tipo_culto(
    data: TipoCultoCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.administrar")),
) -> TipoCultoOut:
    try:
        tipo = await service.crear_tipo_culto(
            db, data.nombre, data.clasificacion, data.dia_semana_oficial, data.cuenta_para_membresia
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return TipoCultoOut.model_validate(tipo)


@router.put("/tipos-culto/{tipo_culto_id}", response_model=TipoCultoOut)
async def actualizar_tipo_culto(
    tipo_culto_id: uuid.UUID,
    data: TipoCultoUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.administrar")),
) -> TipoCultoOut:
    try:
        tipo = await service.actualizar_tipo_culto(db, tipo_culto_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TipoCultoOut.model_validate(tipo)


# ---------------------------------------------------------------------------
# Cultos
# ---------------------------------------------------------------------------


@router.post("/cultos", response_model=CultoOut, status_code=status.HTTP_201_CREATED)
async def crear_culto(
    data: CultoCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> CultoOut:
    try:
        culto = await service.crear_culto(
            db, data.fecha, data.tipo_culto_id, data.sociedad, data.observaciones
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _culto_out(culto)


@router.get("/cultos", response_model=list[CultoListaItemOut])
async def listar_cultos(
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    tipo_culto_id: uuid.UUID | None = None,
    limit: int = Query(default=100, le=500),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> list[CultoListaItemOut]:
    filas = await service.listar_cultos(db, fecha_desde, fecha_hasta, tipo_culto_id, limit)
    return [
        CultoListaItemOut(**fila, dia_semana=service.nombre_dia_semana(fila["fecha"]))
        for fila in filas
    ]


@router.get("/cultos/{culto_id}", response_model=CultoOut)
async def obtener_culto(
    culto_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> CultoOut:
    culto = await service.obtener_culto(db, culto_id)
    if culto is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Culto no encontrado")
    return _culto_out(culto)


@router.put("/cultos/{culto_id}", response_model=CultoOut)
async def actualizar_culto(
    culto_id: uuid.UUID,
    data: CultoUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> CultoOut:
    try:
        culto = await service.actualizar_culto(db, culto_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _culto_out(culto)


@router.delete("/cultos/{culto_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_culto(
    culto_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> None:
    try:
        await service.eliminar_culto(db, culto_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Registros de asistencia
# ---------------------------------------------------------------------------


@router.post("/registros", response_model=RegistroAsistenciaOut, status_code=status.HTTP_201_CREATED)
async def registrar_asistencia(
    data: RegistrarAsistenciaRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> RegistroAsistenciaOut:
    try:
        registro = await service.registrar_asistencia(
            db,
            data.culto_id,
            data.persona_id,
            data.nombres_nuevo,
            data.apellidos_nuevo,
            data.observaciones,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return RegistroAsistenciaOut.model_validate(registro)


@router.put("/registros/{registro_id}", response_model=RegistroAsistenciaOut)
async def actualizar_registro(
    registro_id: uuid.UUID,
    data: ActualizarRegistroRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> RegistroAsistenciaOut:
    try:
        registro = await service.actualizar_registro(db, registro_id, data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return RegistroAsistenciaOut.model_validate(registro)


@router.delete("/registros/{registro_id}", status_code=status.HTTP_204_NO_CONTENT)
async def eliminar_registro(
    registro_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.registrar")),
) -> None:
    try:
        await service.eliminar_registro(db, registro_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/registros", response_model=list[RegistroAsistenciaDetalleOut])
async def listar_registros(
    nombre: str | None = None,
    culto_id: uuid.UUID | None = None,
    tipo_culto_id: uuid.UUID | None = None,
    clasificacion: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    persona_id: uuid.UUID | None = None,
    limit: int = Query(default=200, le=2000),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> list[RegistroAsistenciaDetalleOut]:
    filas = await service.listar_registros(
        db, nombre, culto_id, tipo_culto_id, clasificacion, fecha_desde, fecha_hasta,
        persona_id, limit,
    )
    return [
        RegistroAsistenciaDetalleOut(**fila, dia_semana=service.nombre_dia_semana(fila["fecha"]))
        for fila in filas
    ]


@router.get("/registros/exportar")
async def exportar_registros(
    nombre: str | None = None,
    culto_id: uuid.UUID | None = None,
    tipo_culto_id: uuid.UUID | None = None,
    clasificacion: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> Response:
    filas = await service.listar_registros(
        db, nombre, culto_id, tipo_culto_id, clasificacion, fecha_desde, fecha_hasta, limit=2000
    )
    contenido = await service.exportar_registros_excel(filas)
    return Response(
        content=contenido,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=asistencia.xlsx"},
    )


@router.get("/nombres", response_model=list[NombreUnicoOut])
async def listar_nombres(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> list[NombreUnicoOut]:
    """Nombres unicos del historial con conteo y comprobantes (pag. 6)."""
    filas = await service.listar_nombres_unicos(db)
    return [NombreUnicoOut(**fila) for fila in filas]


@router.get("/comprobantes/{numero_comprobante}", response_model=RegistroAsistenciaDetalleOut)
async def obtener_comprobante(
    numero_comprobante: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> RegistroAsistenciaDetalleOut:
    detalle = await service.obtener_comprobante_detalle(db, numero_comprobante)
    if detalle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado")
    return RegistroAsistenciaDetalleOut(**detalle, dia_semana=service.nombre_dia_semana(detalle["fecha"]))


@router.get("/comprobantes/{numero_comprobante}/pdf")
async def imprimir_comprobante(
    numero_comprobante: int,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("asistencia.ver")),
) -> Response:
    detalle = await service.obtener_comprobante_detalle(db, numero_comprobante)
    if detalle is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprobante no encontrado")

    pdf_bytes = generar_pdf(
        f"COMPROBANTE DE ASISTENCIA Nº {numero_comprobante}",
        campos=service.comprobante_campos(detalle),
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=comprobante_{numero_comprobante}.pdf"
        },
    )
