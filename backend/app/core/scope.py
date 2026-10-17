"""Scope de datos por campo eclesiastico (M16).

Cuando el usuario autenticado tiene un `campo_id` en su JWT, todas las
consultas sobre modelos registrados aqui se filtran automaticamente para
devolver solo filas de ese campo, via el evento SQLAlchemy `do_orm_execute`
con `with_loader_criteria`. Los usuarios sin campo asignado (scope global,
ej. administracion central) ven todo.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from contextvars import ContextVar
from typing import Any

from sqlalchemy.orm import Session, with_loader_criteria
from sqlalchemy.orm.session import ORMExecuteState

_current_campo_id: ContextVar[uuid.UUID | None] = ContextVar("current_campo_id", default=None)

# Modelos registrados para scope de campo: clase -> nombre de la columna FK.
_SCOPED_MODELS: dict[type, str] = {}


def set_current_campo(campo_id: uuid.UUID | None) -> None:
    _current_campo_id.set(campo_id)


def get_current_campo() -> uuid.UUID | None:
    return _current_campo_id.get()


def register_scoped_model(model: type, campo_column: str = "campo_id") -> None:
    """Registra un modelo para que sus consultas se filtren por el campo
    del usuario actual. Debe llamarse una vez al arrancar la app (ver
    app.main)."""
    _SCOPED_MODELS[model] = campo_column


def _criterio_campo(campo_column: str, campo_id: uuid.UUID) -> Callable[[Any], Any]:
    def _criterio(cls: Any) -> Any:
        return getattr(cls, campo_column) == campo_id

    return _criterio


def campo_scope_listener(execute_state: ORMExecuteState) -> None:
    campo_id = get_current_campo()
    if campo_id is None or not execute_state.is_select:
        return

    for model, campo_column in _SCOPED_MODELS.items():
        execute_state.statement = execute_state.statement.options(
            with_loader_criteria(
                model,
                _criterio_campo(campo_column, campo_id),
                include_aliases=True,
            )
        )


def register_scope_listener() -> None:
    from sqlalchemy import event

    event.listen(Session, "do_orm_execute", campo_scope_listener)
