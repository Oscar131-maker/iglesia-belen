from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.audit import before_flush_listener, set_audit_context
from app.core.config import get_settings
from app.core.scope import register_scope_listener, register_scoped_model, set_current_campo
from app.core.security import decode_token
from app.modules.asistencia.events import registrar_handlers as registrar_handlers_asistencia
from app.modules.asistencia.router import router as asistencia_router
from app.modules.beneficios.router import router as beneficios_router
from app.modules.campos.router import router as campos_router
from app.modules.cargos.events import registrar_handlers as registrar_handlers_cargos
from app.modules.cargos.router import router as cargos_router
from app.modules.catalogos.router import router as catalogos_router
from app.modules.comprobantes.events import registrar_handlers as registrar_handlers_comprobantes
from app.modules.comprobantes.router import router as comprobantes_router
from app.modules.documentos.router import router as documentos_router
from app.modules.escuela_dominical.events import (
    registrar_handlers as registrar_handlers_escuela_dominical,
)
from app.modules.escuela_dominical.router import router as escuela_dominical_router
from app.modules.iam.router import admin_router as iam_admin_router
from app.modules.iam.router import router as iam_router
from app.modules.justificaciones.router import router as justificaciones_router
from app.modules.membresia.router import router as membresia_router
from app.modules.parametros.router import router as parametros_router
from app.modules.personas.models import Persona
from app.modules.personas.router import router as personas_router
from app.modules.registros_varios.router import router as registros_varios_router
from app.modules.reportes.router import router as reportes_router
from app.modules.voz_voto.router import router as voz_voto_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def audit_context_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    user_id = None
    campo_id: uuid.UUID | None = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            payload = decode_token(auth_header.removeprefix("Bearer "))
            user_id = payload.get("sub")
            campo_claim = payload.get("campo_id")
            campo_id = uuid.UUID(campo_claim) if campo_claim else None
        except Exception:  # noqa: BLE001
            user_id = None
    ip_address = request.client.host if request.client else None
    set_audit_context(user_id=user_id, ip_address=ip_address)
    set_current_campo(campo_id)
    return await call_next(request)


@app.middleware("http")
async def db_transaction_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Commit de la sesion antes de enviar la respuesta: `get_db` (ver
    core/db.py) deja la sesion en request.state y aqui se confirma. Si
    el commit falla la request devuelve 500 en vez de un 200 falso, y
    cualquier lectura posterior del mismo cliente ya ve el dato."""
    response = await call_next(request)
    session = getattr(request.state, "db_session", None)
    if session is not None:
        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
    return response


# Listener de auditoria (M04): antes de cada flush registra diffs de
# session.new / session.dirty / session.deleted.
event.listen(Session, "before_flush", before_flush_listener)

# Scope de datos por campo (M16): registrar aqui cada modelo que deba
# filtrarse automaticamente por el campo_id del usuario autenticado.
register_scoped_model(Persona)
register_scope_listener()

# Handlers sincronos de eventos de dominio entre modulos: M07 Cargos
# escucha RestauracionIniciada; M10 Asistencia y M11 Comprobantes escuchan
# PersonasFusionadas para reasignar sus FKs en la misma transaccion.
registrar_handlers_cargos()
registrar_handlers_asistencia()
registrar_handlers_comprobantes()
registrar_handlers_escuela_dominical()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


api_router_prefix = settings.api_v1_prefix
app.include_router(iam_router, prefix=api_router_prefix)
app.include_router(iam_admin_router, prefix=api_router_prefix)
app.include_router(justificaciones_router, prefix=api_router_prefix)
app.include_router(parametros_router, prefix=api_router_prefix)
app.include_router(catalogos_router, prefix=api_router_prefix)
app.include_router(campos_router, prefix=api_router_prefix)
app.include_router(cargos_router, prefix=api_router_prefix)
app.include_router(personas_router, prefix=api_router_prefix)
app.include_router(asistencia_router, prefix=api_router_prefix)
app.include_router(comprobantes_router, prefix=api_router_prefix)
app.include_router(membresia_router, prefix=api_router_prefix)
app.include_router(voz_voto_router, prefix=api_router_prefix)
app.include_router(documentos_router, prefix=api_router_prefix)
app.include_router(escuela_dominical_router, prefix=api_router_prefix)
app.include_router(registros_varios_router, prefix=api_router_prefix)
app.include_router(beneficios_router, prefix=api_router_prefix)
app.include_router(reportes_router, prefix=api_router_prefix)

# Todos los modulos de la Fase F0 tienen su router conectado.
