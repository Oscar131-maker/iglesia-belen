"""Interfaz publica del modulo Personas (M05)."""

from __future__ import annotations

import unicodedata
import uuid
from datetime import date
from typing import Any, Protocol

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import DomainEvent, event_bus
from app.core.outbox import encolar_evento
from app.modules.personas.models import Persona, VinculoFamiliar


class PersonasFusionadas(DomainEvent):
    name = "PersonasFusionadas"


# Estados civiles que "adultizan" la categoria aunque la edad sea de
# adolescente/joven (nota de la pag. 2 del documento).
_ESTADOS_CIVILES_ADULTOS = {"casado", "viudo", "divorciado", "union_hecho"}

# Campos editables via PUT /personas/{id} (perfil completo, pag. 2).
CAMPOS_EDITABLES = (
    "nombres",
    "apellidos",
    "nombre_corto",
    "cedula",
    "fecha_nacimiento",
    "sexo",
    "estado_civil",
    "nacionalidad",
    "telefono",
    "email",
    "direccion",
    "barrio",
    "area",
    "municipio",
    "departamento",
    "forma_ingreso",
    "fecha_ingreso",
    "fecha_conversion",
    "fecha_bautismo",
    "iglesia_bautismo",
    "iglesia_procedencia",
    "observaciones",
    "es_miembro",
    "dones",
    "campo_id",
)


def normalizar_nombre_completo(nombres: str, apellidos: str) -> str:
    """Replica en Python la normalizacion `unaccent(lower(...))` usada por
    el indice pg_trgm, para no depender de un trigger de base de datos que
    todavia no existe (no hay migraciones generadas). Publica porque otros
    modulos (asistencia, escuela_dominical) la usan para busqueda rapida
    por nombre sin duplicar la logica."""
    texto = f"{nombres.strip()} {apellidos.strip()}".lower()
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def calcular_edad(fecha_nacimiento: date | None, referencia: date | None = None) -> int | None:
    if fecha_nacimiento is None:
        return None
    hoy = referencia or date.today()
    edad = hoy.year - fecha_nacimiento.year
    if (hoy.month, hoy.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    return edad


class _PerfilCategoria(Protocol):
    """Subconjunto de Persona que la categoria necesita; permite llamar a
    calcular_categoria desde otros modulos con filas de SQL crudo."""

    fecha_nacimiento: date | None
    estado_civil: str | None
    sexo: str | None


def calcular_categoria(persona: _PerfilCategoria, referencia: date | None = None) -> str | None:
    """Categoria demografica automatica (pag. 2): adolescente 12-17,
    joven 18-30, caballero/dama 31-60, anciano 61+. Menores de 12: nino.
    Adolescentes/jovenes con estado civil adulto pasan a caballero/dama."""
    edad = calcular_edad(persona.fecha_nacimiento, referencia)
    if edad is None:
        return None

    adulto_por_estado = persona.estado_civil in _ESTADOS_CIVILES_ADULTOS
    if edad < 12:
        return "nino"
    if edad < 18 and not adulto_por_estado:
        return "adolescente"
    if edad < 31 and not adulto_por_estado:
        return "joven"
    es_varon = persona.sexo != "mujer"
    if edad < 61:
        return "caballero" if es_varon else "dama"
    return "anciano" if es_varon else "anciana"


async def _asignar_codigo_miembro(session: AsyncSession, persona: Persona) -> None:
    if persona.codigo_miembro is None:
        codigo = (await session.execute(text("SELECT nextval('miembro_codigo_seq')"))).scalar_one()
        persona.codigo_miembro = codigo


async def crear_persona(
    session: AsyncSession,
    nombres: str,
    apellidos: str,
    es_miembro: bool = False,
    fecha_nacimiento: date | None = None,
    **kwargs: Any,
) -> Persona:
    extras = {
        k: v
        for k, v in kwargs.items()
        if k in CAMPOS_EDITABLES and k not in ("nombres", "apellidos", "es_miembro", "fecha_nacimiento")
    }
    persona = Persona(
        nombres=nombres.strip(),
        apellidos=apellidos.strip(),
        nombre_normalizado=normalizar_nombre_completo(nombres, apellidos),
        es_miembro=es_miembro,
        fecha_nacimiento=fecha_nacimiento,
        **extras,
    )
    if es_miembro:
        await _asignar_codigo_miembro(session, persona)
    session.add(persona)
    await session.flush()
    return persona


async def actualizar_persona(
    session: AsyncSession, persona_id: uuid.UUID, cambios: dict[str, Any]
) -> Persona:
    persona = await session.get(Persona, persona_id)
    if persona is None:
        raise ValueError("Persona no encontrada")

    for campo, valor in cambios.items():
        if campo in CAMPOS_EDITABLES:
            setattr(persona, campo, valor)

    if "nombres" in cambios or "apellidos" in cambios:
        persona.nombre_normalizado = normalizar_nombre_completo(
            persona.nombres, persona.apellidos
        )
    # Convertir visita en miembro asigna el codigo unico (pag. 2).
    if persona.es_miembro:
        await _asignar_codigo_miembro(session, persona)

    await session.flush()
    return persona


async def buscar_o_crear_visita(session: AsyncSession, nombres: str, apellidos: str) -> Persona:
    """Usado por los modulos de registro de asistencia (M10) y Escuela
    Dominical cuando el usuario escribe un nombre que no selecciono de la
    busqueda rapida: reutiliza la persona si el nombre normalizado ya
    existe (evita duplicados), o la crea como visita (`es_miembro=False`).
    """
    normalizado = normalizar_nombre_completo(nombres, apellidos)
    stmt = select(Persona).where(
        Persona.nombre_normalizado == normalizado, Persona.fusionada_en_id.is_(None)
    )
    result = await session.execute(stmt)
    existente = result.scalar_one_or_none()
    if existente is not None:
        return existente
    return await crear_persona(session, nombres, apellidos, es_miembro=False)


async def obtener(session: AsyncSession, persona_id: uuid.UUID) -> Persona | None:
    return await session.get(Persona, persona_id)


async def listar(
    session: AsyncSession,
    es_miembro: bool | None = None,
    campo_id: uuid.UUID | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Persona], int]:
    """Listado paginado de personas no fusionadas, en orden alfabetico.
    Devuelve (items, total) para que la UI pueda paginar."""
    base = select(Persona).where(Persona.fusionada_en_id.is_(None))
    if es_miembro is not None:
        base = base.where(Persona.es_miembro.is_(es_miembro))
    if campo_id is not None:
        base = base.where(Persona.campo_id == campo_id)
    total = (
        await session.execute(select(func.count()).select_from(base.subquery()))
    ).scalar_one()
    stmt = base.order_by(Persona.apellidos, Persona.nombres).limit(limit).offset(offset)
    result = await session.execute(stmt)
    return list(result.scalars().all()), total


async def buscar(session: AsyncSession, query: str, limit: int = 15) -> list[tuple[Persona, float]]:
    """Busqueda difusa: miembros primero, luego visitas; dentro de cada
    grupo ordenado por similarity DESC. Requiere pg_trgm + unaccent."""
    normalizado = func.unaccent(func.lower(query))
    similarity_expr = func.similarity(Persona.nombre_normalizado, normalizado)

    stmt = (
        select(Persona, similarity_expr.label("similarity"))
        .where(Persona.fusionada_en_id.is_(None))
        .where(similarity_expr > 0.1)
        .order_by(Persona.es_miembro.desc(), similarity_expr.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    return [(row.Persona, row.similarity) for row in result]


# ---------------------------------------------------------------------------
# Grupo familiar (pag. 2)
# ---------------------------------------------------------------------------


async def listar_familia(session: AsyncSession, persona_id: uuid.UUID) -> list[dict[str, Any]]:
    """Devuelve los vinculos familiares de la persona con el nombre del
    familiar resuelto. `inverso=True` indica que el parentesco fue
    declarado desde el otro lado (el familiar es quien tiene ese
    parentesco con la persona consultada)."""
    sql = text(
        """
        SELECT v.id, v.persona_id, v.familiar_id, v.parentesco,
               p.nombres AS familiar_nombres, p.apellidos AS familiar_apellidos
        FROM vinculos_familiares v
        JOIN personas p ON p.id = v.familiar_id
        WHERE v.persona_id = :pid
        UNION ALL
        SELECT v.id, v.persona_id, v.familiar_id, v.parentesco,
               p.nombres AS familiar_nombres, p.apellidos AS familiar_apellidos
        FROM vinculos_familiares v
        JOIN personas p ON p.id = v.persona_id
        WHERE v.familiar_id = :pid AND v.persona_id != :pid
        ORDER BY 5, 6
        """
    )
    result = await session.execute(sql, {"pid": persona_id})
    filas = []
    for row in result:
        fila = dict(row._mapping)
        fila["inverso"] = fila["persona_id"] != persona_id
        fila["otro_id"] = fila["persona_id"] if fila["inverso"] else fila["familiar_id"]
        filas.append(fila)
    return filas


async def agregar_familiar(
    session: AsyncSession, persona_id: uuid.UUID, familiar_id: uuid.UUID, parentesco: str
) -> VinculoFamiliar:
    if persona_id == familiar_id:
        raise ValueError("Una persona no puede ser familiar de si misma")
    if await session.get(Persona, persona_id) is None or await session.get(
        Persona, familiar_id
    ) is None:
        raise ValueError("Persona no encontrada")
    vinculo = VinculoFamiliar(
        persona_id=persona_id, familiar_id=familiar_id, parentesco=parentesco
    )
    session.add(vinculo)
    await session.flush()
    return vinculo


async def quitar_familiar(session: AsyncSession, vinculo_id: uuid.UUID) -> None:
    vinculo = await session.get(VinculoFamiliar, vinculo_id)
    if vinculo is None:
        raise ValueError("Vinculo no encontrado")
    await session.delete(vinculo)


async def fusionar(
    session: AsyncSession, persona_origen_id: uuid.UUID, persona_destino_id: uuid.UUID
) -> None:
    """Fusiona persona_origen dentro de persona_destino en una sola
    transaccion. Handlers sincronos reasignan FKs en M10 (asistencia),
    M11 (comprobantes) y M15 (cargos). Luego se encola un evento outbox
    para recalcular M13 de la persona destino."""
    origen = await session.get(Persona, persona_origen_id)
    destino = await session.get(Persona, persona_destino_id)
    if origen is None or destino is None:
        raise ValueError("Persona origen o destino no encontrada")

    evento = PersonasFusionadas(
        payload={"origen_id": str(persona_origen_id), "destino_id": str(persona_destino_id)}
    )
    # Reasignacion de FKs en otros modulos via handlers sincronos registrados
    # en sus respectivos events.py (suscritos al arrancar la app).
    await event_bus.publish_sync(session, evento)

    origen.fusionada_en_id = persona_destino_id

    await encolar_evento(
        session,
        tipo_evento="AsistenciaRegistrada",
        payload={"miembro_ids": [str(persona_destino_id)]},
    )
