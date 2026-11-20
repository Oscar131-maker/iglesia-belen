"""Interfaz publica del modulo IAM (M01).

Ningun otro modulo debe importar app.modules.iam.models directamente;
deben usar las funciones de este archivo.
"""

from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.modules.iam.models import PasswordResetToken, Permiso, Rol, Usuario

RESET_TOKEN_TTL_MINUTES = 60

# Catalogo de permisos reconocidos por la API. Se usa para poblar la tabla
# `permisos` y para que la pantalla de administracion de roles muestre
# opciones validas.
PERMISOS_CATALOGO: dict[str, str] = {
    "personas.ver": "Ver personas y perfiles",
    "personas.editar": "Crear/editar personas y familia",
    "personas.fusionar": "Fusionar personas duplicadas",
    "membresia.ver": "Ver estado de membresia",
    "membresia.editar": "Baja/activacion/restauracion de membresia",
    "asistencia.ver": "Ver registros de asistencia",
    "asistencia.registrar": "Registrar y editar asistencia",
    "asistencia.administrar": "Administrar tipos de culto",
    "escuela_dominical.ver": "Ver registros de Escuela Dominical",
    "escuela_dominical.registrar": "Registrar/editar Escuela Dominical",
    "escuela_dominical.administrar": "Administrar clases de Escuela Dominical",
    "justificaciones.ver": "Ver justificaciones de ausencias",
    "justificaciones.editar": "Registrar/eliminar justificaciones",
    "registros.ver": "Ver registros varios (bautismos, matrimonios...)",
    "registros.editar": "Crear/editar/eliminar registros varios",
    "beneficios.ver": "Ver beneficios",
    "beneficios.editar": "Crear/editar/eliminar beneficios",
    "comprobantes.ver": "Ver comprobantes financieros",
    "comprobantes.emitir": "Emitir comprobantes financieros",
    "cargos.ver": "Ver cargos",
    "cargos.asignar": "Asignar/finalizar cargos",
    "cargos.administrar": "Administrar tipos de cargo",
    "voz_voto.ver": "Ver sesiones de voz y voto",
    "voz_voto.administrar": "Crear/cerrar sesiones de voz y voto",
    "campos.ver": "Ver campos eclesiasticos",
    "campos.editar": "Administrar campos eclesiasticos",
    "catalogos.ver": "Ver catalogos",
    "catalogos.editar": "Administrar catalogos",
    "parametros.ver": "Ver parametros del sistema",
    "parametros.editar": "Editar parametros del sistema",
    "reportes.ver": "Ver dashboard y reportes",
    "documentos.exportar": "Exportar documentos",
    "iam.administrar": "Administrar usuarios, roles y permisos",
}

# UUID fijo del administrador de emergencia definido en .env. No existe
# como fila en `usuarios`; solo sirve para identificarlo en el JWT.
ENV_ADMIN_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


def _usuario_admin_env() -> Usuario | None:
    """Construye un Usuario transitorio (sin fila en BD) cuando el admin
    esta definido via ADMIN_EMAIL/ADMIN_PASSWORD en el entorno."""
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        return None
    permiso_total = Permiso(codigo="*", descripcion="Acceso total (admin .env)")
    return Usuario(
        id=ENV_ADMIN_ID,
        email=settings.admin_email,
        password_hash="",
        nombre_completo="Administrador",
        activo=True,
        campo_id=None,
        roles=[Rol(nombre="Administrador", permisos=[permiso_total])],
    )


async def autenticar(session: AsyncSession, email: str, password: str) -> Usuario | None:
    # Las credenciales del admin de entorno viven en .env y se validan
    # sin tocar la BD; si el email coincide, no se consulta `usuarios`.
    admin_env = _usuario_admin_env()
    if admin_env is not None and secrets.compare_digest(
        email.lower(), admin_env.email.lower()
    ):
        if secrets.compare_digest(password, get_settings().admin_password):
            return admin_env
        return None

    # selectinload evita lazy-load de roles/permisos dentro del contexto
    # async (emitir_tokens itera usuario.roles -> rol.permisos).
    stmt = (
        select(Usuario)
        .options(selectinload(Usuario.roles).selectinload(Rol.permisos))
        .where(Usuario.email == email, Usuario.activo.is_(True))
    )
    result = await session.execute(stmt)
    usuario = result.scalar_one_or_none()
    if usuario is None or not verify_password(password, usuario.password_hash):
        return None
    return usuario


def emitir_tokens(usuario: Usuario) -> tuple[str, str]:
    permisos = sorted({p.codigo for rol in usuario.roles for p in rol.permisos})
    claims = {"permisos": permisos, "campo_id": str(usuario.campo_id) if usuario.campo_id else None}
    access = create_access_token(str(usuario.id), claims)
    refresh = create_refresh_token(str(usuario.id))
    return access, refresh


async def obtener_usuario(session: AsyncSession, usuario_id: uuid.UUID) -> Usuario | None:
    if usuario_id == ENV_ADMIN_ID:
        return _usuario_admin_env()
    stmt = (
        select(Usuario)
        .options(selectinload(Usuario.roles).selectinload(Rol.permisos))
        .where(Usuario.id == usuario_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def crear_usuario(
    session: AsyncSession,
    email: str,
    password: str,
    nombre_completo: str,
    rol_ids: list[uuid.UUID] | None = None,
    campo_id: uuid.UUID | None = None,
) -> Usuario:
    usuario = Usuario(
        email=email,
        password_hash=hash_password(password),
        nombre_completo=nombre_completo,
        campo_id=campo_id,
    )
    if rol_ids:
        result = await session.execute(select(Rol).where(Rol.id.in_(rol_ids)))
        usuario.roles = list(result.scalars().all())
    session.add(usuario)
    await session.flush()
    return usuario


# ---------------------------------------------------------------------------
# Administracion de usuarios y roles (pag. 11 del documento)
# ---------------------------------------------------------------------------


async def listar_usuarios(session: AsyncSession) -> list[Usuario]:
    stmt = select(Usuario).options(selectinload(Usuario.roles)).order_by(Usuario.email)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def actualizar_usuario(
    session: AsyncSession,
    usuario_id: uuid.UUID,
    activo: bool | None = None,
    nombre_completo: str | None = None,
    rol_ids: list[uuid.UUID] | None = None,
    campo_id: uuid.UUID | None = None,
    nueva_password: str | None = None,
) -> Usuario:
    usuario = await obtener_usuario(session, usuario_id)
    if usuario is None or usuario.id == ENV_ADMIN_ID:
        raise ValueError("Usuario no encontrado")
    if activo is not None:
        usuario.activo = activo
    if nombre_completo is not None:
        usuario.nombre_completo = nombre_completo
    if rol_ids is not None:
        result = await session.execute(select(Rol).where(Rol.id.in_(rol_ids)))
        usuario.roles = list(result.scalars().all())
    if campo_id is not None:
        usuario.campo_id = campo_id
    if nueva_password:
        usuario.password_hash = hash_password(nueva_password)
    return usuario


async def listar_roles(session: AsyncSession) -> list[Rol]:
    stmt = select(Rol).options(selectinload(Rol.permisos)).order_by(Rol.nombre)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def crear_rol(
    session: AsyncSession, nombre: str, permisos_codigos: list[str]
) -> Rol:
    permisos = await _permisos_por_codigo(session, permisos_codigos)
    rol = Rol(nombre=nombre, permisos=permisos)
    session.add(rol)
    await session.flush()
    return rol


async def listar_auditoria(
    session: AsyncSession,
    usuario_id: uuid.UUID | None = None,
    tabla: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:  # devuelve filas serializables del audit_log
    """Consulta de audit_log con el email del usuario que hizo el cambio."""
    sql = """
        SELECT a.id, a.tabla, a.registro_id, a.accion, a.diff,
               u.email AS usuario_email, u.nombre_completo AS usuario_nombre,
               a.ip_address, a.creado_en
        FROM audit_log a
        LEFT JOIN usuarios u ON u.id::text = a.user_id
    """
    condiciones = []
    params: dict[str, Any] = {"limit": limit}
    if usuario_id is not None:
        condiciones.append("a.user_id = :uid")
        params["uid"] = str(usuario_id)
    if tabla is not None:
        condiciones.append("a.tabla = :tabla")
        params["tabla"] = tabla
    if condiciones:
        sql += " WHERE " + " AND ".join(condiciones)
    sql += " ORDER BY a.creado_en DESC LIMIT :limit"
    result = await session.execute(text(sql), params)
    return [dict(row._mapping) for row in result]


async def actualizar_rol(
    session: AsyncSession,
    rol_id: uuid.UUID,
    nombre: str | None = None,
    permisos_codigos: list[str] | None = None,
) -> Rol:
    rol = await session.get(Rol, rol_id)
    if rol is None:
        raise ValueError("Rol no encontrado")
    if nombre is not None:
        rol.nombre = nombre
    if permisos_codigos is not None:
        rol.permisos = await _permisos_por_codigo(session, permisos_codigos)
    return rol


async def _permisos_por_codigo(session: AsyncSession, codigos: list[str]) -> list[Permiso]:
    """Resuelve codigos a filas de `permisos`, creando las que falten con
    la descripcion del catalogo (los permisos se definen en los routers;
    la tabla solo materializa la relacion rol-permiso)."""
    if not codigos:
        return []
    result = await session.execute(select(Permiso).where(Permiso.codigo.in_(codigos)))
    existentes = {p.codigo: p for p in result.scalars().all()}
    permisos: list[Permiso] = []
    for codigo in codigos:
        permiso = existentes.get(codigo)
        if permiso is None:
            permiso = Permiso(
                codigo=codigo, descripcion=PERMISOS_CATALOGO.get(codigo, codigo)
            )
            session.add(permiso)
        permisos.append(permiso)
    await session.flush()
    return permisos


async def listar_permisos(session: AsyncSession) -> list[Permiso]:
    """Permisos materializados en la tabla; completa con el catalogo de
    codigos reconocidos para que la UI pueda ofrecer todos, aunque aun no
    existan filas."""
    result = await session.execute(select(Permiso).order_by(Permiso.codigo))
    existentes = {p.codigo: p for p in result.scalars().all()}
    faltantes = [
        Permiso(codigo=c, descripcion=d)
        for c, d in PERMISOS_CATALOGO.items()
        if c not in existentes
    ]
    return [*existentes.values(), *faltantes]


async def solicitar_recuperacion(session: AsyncSession, email: str) -> str | None:
    """Genera un token de un solo uso (TTL 60 min) y devuelve el token en
    claro para enviarlo por correo. Devuelve None si el email no existe."""
    result = await session.execute(select(Usuario).where(Usuario.email == email))
    usuario = result.scalar_one_or_none()
    if usuario is None:
        return None

    token_plano = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token_plano.encode()).hexdigest()
    expira_en = datetime.now(UTC) + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)

    session.add(
        PasswordResetToken(usuario_id=usuario.id, token_hash=token_hash, expira_en=expira_en)
    )
    return token_plano


async def restablecer_password(
    session: AsyncSession, token_plano: str, nueva_password: str
) -> bool:
    token_hash = hashlib.sha256(token_plano.encode()).hexdigest()
    result = await session.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.usado.is_(False),
        )
    )
    registro = result.scalar_one_or_none()
    if registro is None or registro.expira_en < datetime.now(UTC):
        return False

    usuario = await session.get(Usuario, registro.usuario_id)
    if usuario is None:
        return False

    usuario.password_hash = hash_password(nueva_password)
    registro.usado = True
    return True
