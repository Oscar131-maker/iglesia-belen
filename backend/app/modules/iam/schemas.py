from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    nueva_password: str = Field(min_length=8)


class UsuarioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    nombre_completo: str
    activo: bool
    roles: list[str] = []


# --- Administracion (pag. 11) ---


class UsuarioAdminOut(BaseModel):
    id: uuid.UUID
    email: str
    nombre_completo: str
    activo: bool
    campo_id: uuid.UUID | None = None
    roles: list[str] = []


class UsuarioCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    nombre_completo: str
    rol_ids: list[uuid.UUID] = []
    campo_id: uuid.UUID | None = None


class UsuarioUpdateRequest(BaseModel):
    activo: bool | None = None
    nombre_completo: str | None = None
    rol_ids: list[uuid.UUID] | None = None
    campo_id: uuid.UUID | None = None
    nueva_password: str | None = Field(default=None, min_length=8)


class RolOut(BaseModel):
    id: uuid.UUID
    nombre: str
    permisos: list[str] = []


class RolCreateRequest(BaseModel):
    nombre: str
    permisos: list[str] = []


class RolUpdateRequest(BaseModel):
    nombre: str | None = None
    permisos: list[str] | None = None


class PermisoOut(BaseModel):
    codigo: str
    descripcion: str
