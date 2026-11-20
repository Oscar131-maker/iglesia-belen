from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import (
    CurrentUser,
    decode_token,
    get_current_user,
    require_permission,
)
from app.modules.iam import service
from app.modules.iam.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    PermisoOut,
    ResetPasswordRequest,
    RolCreateRequest,
    RolOut,
    RolUpdateRequest,
    TokenResponse,
    UsuarioAdminOut,
    UsuarioCreateRequest,
    UsuarioOut,
    UsuarioUpdateRequest,
)

settings = get_settings()
router = APIRouter(prefix="/auth", tags=["IAM"])
admin_router = APIRouter(tags=["IAM Admin"])

REFRESH_COOKIE_NAME = "refresh_token"


@router.post("/login", response_model=TokenResponse)
async def login(
    data: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    usuario = await service.autenticar(db, data.email, data.password)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales invalidas"
        )

    access, refresh = service.emitir_tokens(usuario)
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh,
        httponly=True,
        samesite="strict",
        secure=settings.environment != "development",
        max_age=settings.refresh_token_expires_days * 24 * 3600,
    )
    return TokenResponse(access_token=access)


@router.post("/logout")
async def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(REFRESH_COOKIE_NAME)
    return {"ok": True}


@router.post("/forgot")
async def forgot_password(
    data: ForgotPasswordRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, bool]:
    _token = await service.solicitar_recuperacion(db, data.email)
    # TODO: enviar `_token` por fastapi-mail. Siempre responder 200 para no
    # filtrar si el email existe.
    return {"ok": True}


@router.post("/reset")
async def reset_password(
    data: ResetPasswordRequest, db: AsyncSession = Depends(get_db)
) -> dict[str, bool]:
    exito = await service.restablecer_password(db, data.token, data.nueva_password)
    if not exito:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Token invalido o expirado"
        )
    return {"ok": True}


@router.get("/me", response_model=UsuarioOut)
async def me(
    current_user: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> UsuarioOut:
    usuario = await service.obtener_usuario(db, uuid.UUID(current_user.user_id))
    if usuario is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")
    return UsuarioOut.model_validate(
        {**usuario.__dict__, "roles": [r.nombre for r in usuario.roles]}
    )


# ---------------------------------------------------------------------------
# Administracion de usuarios y roles (permiso iam.administrar)
# ---------------------------------------------------------------------------


def _usuario_admin_out(usuario: object) -> UsuarioAdminOut:
    return UsuarioAdminOut(
        id=usuario.id,  # type: ignore[attr-defined]
        email=usuario.email,  # type: ignore[attr-defined]
        nombre_completo=usuario.nombre_completo,  # type: ignore[attr-defined]
        activo=usuario.activo,  # type: ignore[attr-defined]
        campo_id=usuario.campo_id,  # type: ignore[attr-defined]
        roles=[r.nombre for r in usuario.roles],  # type: ignore[attr-defined]
    )


@admin_router.get("/usuarios", response_model=list[UsuarioAdminOut])
async def listar_usuarios(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> list[UsuarioAdminOut]:
    usuarios = await service.listar_usuarios(db)
    return [_usuario_admin_out(u) for u in usuarios]


@admin_router.post(
    "/usuarios", response_model=UsuarioAdminOut, status_code=status.HTTP_201_CREATED
)
async def crear_usuario(
    data: UsuarioCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> UsuarioAdminOut:
    usuario = await service.crear_usuario(
        db, data.email, data.password, data.nombre_completo, data.rol_ids, data.campo_id
    )
    await db.refresh(usuario, ["roles"])
    return _usuario_admin_out(usuario)


@admin_router.put("/usuarios/{usuario_id}", response_model=UsuarioAdminOut)
async def actualizar_usuario(
    usuario_id: uuid.UUID,
    data: UsuarioUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> UsuarioAdminOut:
    try:
        usuario = await service.actualizar_usuario(
            db,
            usuario_id,
            activo=data.activo,
            nombre_completo=data.nombre_completo,
            rol_ids=data.rol_ids,
            campo_id=data.campo_id,
            nueva_password=data.nueva_password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _usuario_admin_out(usuario)


def _rol_out(rol: object) -> RolOut:
    return RolOut(
        id=rol.id,  # type: ignore[attr-defined]
        nombre=rol.nombre,  # type: ignore[attr-defined]
        permisos=[p.codigo for p in rol.permisos],  # type: ignore[attr-defined]
    )


@admin_router.get("/roles", response_model=list[RolOut])
async def listar_roles(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> list[RolOut]:
    roles = await service.listar_roles(db)
    return [_rol_out(r) for r in roles]


@admin_router.post("/roles", response_model=RolOut, status_code=status.HTTP_201_CREATED)
async def crear_rol(
    data: RolCreateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> RolOut:
    rol = await service.crear_rol(db, data.nombre, data.permisos)
    await db.refresh(rol, ["permisos"])
    return _rol_out(rol)


@admin_router.put("/roles/{rol_id}", response_model=RolOut)
async def actualizar_rol(
    rol_id: uuid.UUID,
    data: RolUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> RolOut:
    try:
        rol = await service.actualizar_rol(db, rol_id, data.nombre, data.permisos)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    await db.refresh(rol, ["permisos"])
    return _rol_out(rol)


@admin_router.get("/permisos", response_model=list[PermisoOut])
async def listar_permisos(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> list[PermisoOut]:
    permisos = await service.listar_permisos(db)
    return [PermisoOut(codigo=p.codigo, descripcion=p.descripcion) for p in permisos]


@admin_router.get("/auditoria")
async def listar_auditoria(
    usuario_id: uuid.UUID | None = None,
    tabla: str | None = None,
    limit: int = Query(default=100, le=1000),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_permission("iam.administrar")),
) -> list[dict[str, Any]]:
    """Registro de actividad de usuarios (pag. 11 del documento):
    cada insert/update/delete auditado con el usuario que lo hizo."""
    return await service.listar_auditoria(db, usuario_id, tabla, limit)
