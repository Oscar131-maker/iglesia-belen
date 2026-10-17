"""Interfaz publica del modulo Parametros (M02).

ParametroService.get(clave, fecha) con cache Redis (TTL 10 min),
invalidada en PUT /parametros/{clave}. Cada clave valida su tipo con un
modelo Pydantic especifico (ver schemas.py).

Nota sobre `fecha`: se acepta como parametro para dejar la puerta abierta
a parametros con vigencia historica (ej. "desde tal fecha, el valor X");
la implementacion actual no versiona por fecha y siempre devuelve el
valor vigente en `parametros`.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cache import get_redis
from app.modules.parametros.models import Parametro
from app.modules.parametros.schemas import validar_valor

CACHE_TTL_SECONDS = 10 * 60
CACHE_KEY_PREFIX = "parametro:"


def _cache_key(clave: str) -> str:
    return f"{CACHE_KEY_PREFIX}{clave}"


async def get(session: AsyncSession, clave: str, fecha: date | None = None) -> Any:
    redis = get_redis()
    cacheado = await redis.get(_cache_key(clave))
    if cacheado is not None:
        return json.loads(cacheado)

    parametro = await session.get(Parametro, clave)
    if parametro is None:
        return None

    await redis.set(_cache_key(clave), json.dumps(parametro.valor), ex=CACHE_TTL_SECONDS)
    return parametro.valor


async def listar(session: AsyncSession) -> list[Parametro]:
    result = await session.execute(select(Parametro).order_by(Parametro.clave))
    return list(result.scalars().all())


async def actualizar(
    session: AsyncSession, clave: str, valor: Any, descripcion: str | None = None
) -> Parametro:
    valor_validado = validar_valor(clave, valor)

    parametro = await session.get(Parametro, clave)
    if parametro is None:
        parametro = Parametro(clave=clave, valor=valor_validado, descripcion=descripcion or "")
        session.add(parametro)
    else:
        parametro.valor = valor_validado
        if descripcion is not None:
            parametro.descripcion = descripcion

    await session.flush()

    redis = get_redis()
    await redis.delete(_cache_key(clave))

    return parametro
