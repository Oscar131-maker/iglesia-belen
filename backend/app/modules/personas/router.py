from __future__ import annotations

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import CurrentUser, require_permission
from app.modules.personas import service
from app.modules.personas.models import Persona
from app.modules.personas.schemas import (
    FusionarPersonasRequest,
    PersonaBuscarResultado,
    PersonaCreateRequest,
    PersonaListaOut,
    PersonaOut,
    PersonaUpdateRequest,
    VinculoFamiliarCreateRequest,
    VinculoFamiliarOut,
)

router = APIRouter(prefix="/personas", tags=["Personas"])


def _persona_out(persona: Persona) -> PersonaOut:
    salida = PersonaOut.model_validate(persona)
    salida.edad = service.calcular_edad(persona.fecha_nacimiento)
    salida.categoria = service.calcular_categoria(persona)
    return salida


@router.get("", response_model=PersonaListaOut)
async def listar_personas(
    es_miembro: bool | None = None,
    campo_id: uuid.UUID | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.ver")),
) -> PersonaListaOut:
    personas, total = await service.listar(db, es_miembro, campo_id, limit, offset)
    return PersonaListaOut(items=[_persona_out(p) for p in personas], total=total)


@router.get("/buscar", response_model=list[PersonaBuscarResultado])
async def buscar_personas(
    q: str = Query(min_length=2),
    limit: int = Query(default=15, le=50),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.ver")),
) -> list[PersonaBuscarResultado]:
    resultados = await service.buscar(db, q, limit)
    salida = []
    for persona, similarity in resultados:
        item = PersonaBuscarResultado(
            **_persona_out(persona).model_dump(), similarity=round(similarity, 3)
        )
        salida.append(item)
    return salida


@router.post("", response_model=PersonaOut, status_code=status.HTTP_201_CREATED)
async def crear_persona(
    data: PersonaCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.editar")),
) -> PersonaOut:
    persona = await service.crear_persona(
        db, data.nombres, data.apellidos, data.es_miembro, data.fecha_nacimiento,
        **data.model_dump(exclude={"nombres", "apellidos", "es_miembro", "fecha_nacimiento"}),
    )
    return _persona_out(persona)


@router.get("/{persona_id}", response_model=PersonaOut)
async def obtener_persona(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.ver")),
) -> PersonaOut:
    persona = await service.obtener(db, persona_id)
    if persona is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona no encontrada")
    return _persona_out(persona)


@router.put("/{persona_id}", response_model=PersonaOut)
async def actualizar_persona(
    persona_id: uuid.UUID,
    data: PersonaUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.editar")),
) -> PersonaOut:
    try:
        persona = await service.actualizar_persona(
            db, persona_id, data.model_dump(exclude_unset=True)
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _persona_out(persona)


_EXTENSIONES_FOTO = {".jpg", ".jpeg", ".png", ".webp"}
_MAX_FOTO_BYTES = 5 * 1024 * 1024


@router.post("/{persona_id}/foto", response_model=PersonaOut)
async def subir_foto(
    persona_id: uuid.UUID,
    archivo: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.editar")),
) -> PersonaOut:
    """Sube la fotografia del perfil (campo opcional de pag. 2)."""
    persona = await service.obtener(db, persona_id)
    if persona is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona no encontrada")
    ext = Path(archivo.filename or "").suffix.lower()
    if ext not in _EXTENSIONES_FOTO:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Formato no soportado (jpg, png, webp)",
        )
    contenido = await archivo.read()
    if len(contenido) > _MAX_FOTO_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="La foto excede 5MB"
        )
    directorio = os.path.join(get_settings().storage_path, "fotos")
    os.makedirs(directorio, exist_ok=True)
    ruta_relativa = f"fotos/{persona_id}{ext}"
    with open(os.path.join(get_settings().storage_path, ruta_relativa), "wb") as f:
        f.write(contenido)
    persona.foto_path = ruta_relativa
    return _persona_out(persona)


@router.get("/{persona_id}/foto")
async def obtener_foto(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.ver")),
) -> FileResponse:
    persona = await service.obtener(db, persona_id)
    if persona is None or not persona.foto_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sin foto")
    ruta = os.path.join(get_settings().storage_path, persona.foto_path)
    if not os.path.isfile(ruta):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sin foto")
    return FileResponse(ruta)


@router.post("/fusionar")
async def fusionar_personas(
    data: FusionarPersonasRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.fusionar")),
) -> dict[str, bool]:
    await service.fusionar(db, data.persona_origen_id, data.persona_destino_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Grupo familiar
# ---------------------------------------------------------------------------


@router.get("/{persona_id}/familia", response_model=list[VinculoFamiliarOut])
async def listar_familia(
    persona_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.ver")),
) -> list[VinculoFamiliarOut]:
    filas = await service.listar_familia(db, persona_id)
    return [VinculoFamiliarOut(**fila) for fila in filas]


@router.post(
    "/{persona_id}/familia",
    response_model=VinculoFamiliarOut,
    status_code=status.HTTP_201_CREATED,
)
async def agregar_familiar(
    persona_id: uuid.UUID,
    data: VinculoFamiliarCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.editar")),
) -> VinculoFamiliarOut:
    try:
        vinculo = await service.agregar_familiar(
            db, persona_id, data.familiar_id, data.parentesco
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return VinculoFamiliarOut(
        id=vinculo.id,
        otro_id=vinculo.familiar_id,
        parentesco=vinculo.parentesco,
        inverso=False,
        familiar_nombres="",
        familiar_apellidos="",
    )


@router.delete("/familia/{vinculo_id}", status_code=status.HTTP_204_NO_CONTENT)
async def quitar_familiar(
    vinculo_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("personas.editar")),
) -> None:
    try:
        await service.quitar_familiar(db, vinculo_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
