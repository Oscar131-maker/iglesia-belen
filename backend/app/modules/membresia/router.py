from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.pdf import generar_pdf
from app.core.security import CurrentUser, require_permission
from app.modules.membresia import service
from app.modules.membresia.schemas import (
    BajaRequest,
    HistorialEstadoMembresiaOut,
    RegistroMembresiaOut,
)
from app.modules.personas import service as personas_service

router = APIRouter(prefix="/membresia", tags=["Membresia"])


@router.get("/{persona_id}", response_model=RegistroMembresiaOut)
async def obtener_estado(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.ver")),
) -> RegistroMembresiaOut:
    registro = await service.obtener_o_crear(db, persona_id)
    return RegistroMembresiaOut.model_validate(registro)


@router.post("/{persona_id}/recalcular", response_model=RegistroMembresiaOut)
async def recalcular_estado(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> RegistroMembresiaOut:
    registro = await service.recalcular_estado_persona(db, persona_id)
    return RegistroMembresiaOut.model_validate(registro)


@router.post("/{persona_id}/baja", response_model=RegistroMembresiaOut)
async def dar_baja(
    persona_id: uuid.UUID,
    data: BajaRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> RegistroMembresiaOut:
    registro = await service.dar_baja(db, persona_id, data.motivo)
    return RegistroMembresiaOut.model_validate(registro)


@router.post("/{persona_id}/activar", response_model=RegistroMembresiaOut)
async def activar(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> RegistroMembresiaOut:
    registro = await service.activar(db, persona_id)
    return RegistroMembresiaOut.model_validate(registro)


@router.post("/{persona_id}/restauracion", response_model=RegistroMembresiaOut)
async def iniciar_restauracion(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> RegistroMembresiaOut:
    registro = await service.iniciar_restauracion(db, persona_id)
    return RegistroMembresiaOut.model_validate(registro)


@router.post("/{persona_id}/restauracion/finalizar", response_model=RegistroMembresiaOut)
async def finalizar_restauracion(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> RegistroMembresiaOut:
    registro = await service.finalizar_restauracion(db, persona_id)
    return RegistroMembresiaOut.model_validate(registro)


@router.get("/{persona_id}/historial", response_model=list[HistorialEstadoMembresiaOut])
async def historial(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.ver")),
) -> list[HistorialEstadoMembresiaOut]:
    items = await service.historial(db, persona_id)
    return [HistorialEstadoMembresiaOut.model_validate(h) for h in items]


async def _pdf_membresia(
    db: AsyncSession, persona_id: uuid.UUID, titulo: str, cuerpo: str, nombre_archivo: str
) -> Response:
    persona = await personas_service.obtener(db, persona_id)
    if persona is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona no encontrada")
    registro = await service.obtener_o_crear(db, persona_id)

    nombre = f"{persona.nombres} {persona.apellidos}".strip()
    cuerpo_plano = cuerpo.format(
        nombre=nombre,
        codigo=persona.codigo_miembro or "-",
        estado=registro.estado,
        fecha=datetime.now().strftime("%d/%m/%Y"),
    )
    pdf = generar_pdf(titulo, cuerpo=cuerpo_plano)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{nombre_archivo}"'},
    )


@router.get("/{persona_id}/constancia")
async def constancia_miembro_activo(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.ver")),
) -> Response:
    cuerpo = (
        "Por medio de la presente se hace constar que {nombre} "
        "(código de miembro {codigo}) es miembro de la Iglesia Bautista "
        "Belén y se encuentra en estado {estado}. "
        "Emitida el {fecha}."
    )
    return await _pdf_membresia(db, persona_id, "CONSTANCIA DE MIEMBRO", cuerpo, "constancia.pdf")


@router.get("/{persona_id}/carta-traslado")
async def carta_traslado(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("membresia.editar")),
) -> Response:
    cuerpo = (
        "Por medio de la presente la Iglesia Bautista Belén traslada la "
        "membresía de {nombre} (código {codigo}) a la "
        "iglesia destinataria, recomendándolo como miembro en estado "
        "{estado}. Emitida el {fecha}."
    )
    return await _pdf_membresia(db, persona_id, "CARTA DE TRASLADO", cuerpo, "carta_traslado.pdf")
