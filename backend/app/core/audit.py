"""Middleware y listener de auditoria (M04).

El middleware fija un ContextVar con user_id e IP por request. El listener
SQLAlchemy `before_flush` recorre session.new/dirty/deleted y escribe el
diff en audit_log (JSONB).
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, String, inspect
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base


@dataclass(frozen=True)
class AuditContext:
    user_id: str | None
    ip_address: str | None


_audit_context: ContextVar[AuditContext | None] = ContextVar("audit_context", default=None)

_DEFAULT_AUDIT_CONTEXT = AuditContext(user_id=None, ip_address=None)


def set_audit_context(user_id: str | None, ip_address: str | None) -> None:
    _audit_context.set(AuditContext(user_id=user_id, ip_address=ip_address))


def get_audit_context() -> AuditContext:
    return _audit_context.get() or _DEFAULT_AUDIT_CONTEXT


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    tabla: Mapped[str] = mapped_column(String(128))
    registro_id: Mapped[str] = mapped_column(String(128))
    accion: Mapped[str] = mapped_column(String(16))  # insert | update | delete
    diff: Mapped[dict[str, Any]] = mapped_column(JSON)
    user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


def _jsonable(value: Any) -> Any:
    """`diff` es una columna JSON: convierte tipos no serializables
    (date, Decimal, UUID...) a str para que el INSERT no falle."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    return str(value)


def _diff_for(obj: Any) -> dict[str, Any]:
    state = inspect(obj)
    diff: dict[str, Any] = {}
    for attr in state.attrs:
        history = attr.history
        if history.has_changes():
            diff[attr.key] = {
                "antes": _jsonable(history.deleted[0] if history.deleted else None),
                "despues": _jsonable(history.added[0] if history.added else None),
            }
    return diff


def before_flush_listener(session: Session, flush_context: Any, instances: Any) -> None:
    ctx = get_audit_context()
    entries: list[AuditLog] = []

    for obj in session.new:
        if isinstance(obj, AuditLog):
            continue
        entries.append(
            AuditLog(
                tabla=obj.__tablename__,
                registro_id=str(getattr(obj, "id", "")),
                accion="insert",
                diff={"despues": "nuevo registro"},
                user_id=ctx.user_id,
                ip_address=ctx.ip_address,
            )
        )

    for obj in session.dirty:
        if isinstance(obj, AuditLog):
            continue
        diff = _diff_for(obj)
        if diff:
            entries.append(
                AuditLog(
                    tabla=obj.__tablename__,
                    registro_id=str(getattr(obj, "id", "")),
                    accion="update",
                    diff=diff,
                    user_id=ctx.user_id,
                    ip_address=ctx.ip_address,
                )
            )

    for obj in session.deleted:
        if isinstance(obj, AuditLog):
            continue
        entries.append(
            AuditLog(
                tabla=obj.__tablename__,
                registro_id=str(getattr(obj, "id", "")),
                accion="delete",
                diff={"antes": "registro eliminado"},
                user_id=ctx.user_id,
                ip_address=ctx.ip_address,
            )
        )

    for entry in entries:
        session.add(entry)
