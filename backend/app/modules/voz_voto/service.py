"""Interfaz publica del modulo Voz y Voto (M14).

Reglas de elegibilidad para sesiones de negocios ordinarias (pag. 9 del
documento de requerimientos), evaluadas contra el MES ANTERIOR a la fecha
de la sesion:

- >=10 cultos regulares del mes anterior (8 si vive fuera del barrio),
  contando los dias justificados como asistidos.
- >=1 asistencia a una de las ultimas tres sesiones de negocios.
- Ancianos (61+) solo requieren la asistencia a sesiones, sin minimo de
  cultos.
- Miembros nuevos (ingreso dentro del periodo evaluado) tienen voz y voto.
- Solo a partir de los 15 anos.
- En restauracion o disciplina: no tiene voz y voto.
- Estado "baja": no aparece en la evaluacion.

La elegibilidad se consulta con SQL crudo sobre las tablas de personas,
membresia, asistencia y justificaciones en lugar de importar sus modelos
ORM, para respetar la regla de import-linter de que cada modulo solo
expone su service.py.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from types import SimpleNamespace
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.justificaciones import service as justificaciones_service
from app.modules.personas import service as personas_service
from app.modules.voz_voto.models import SesionVozVoto

CULTOS_REQUERIDOS = 10
CULTOS_REQUERIDOS_FUERA_BARRIO = 8
EDAD_MINIMA = 15
EDAD_ANCIANO = 61


def _mes_anterior(fecha: date) -> tuple[date, date]:
    primer_dia = fecha.replace(day=1)
    ultimo_mes_prev = primer_dia - primer_dia.resolution
    mes_desde = ultimo_mes_prev.replace(day=1)
    return mes_desde, ultimo_mes_prev


async def crear_sesion(session: AsyncSession, fecha: date, descripcion: str) -> SesionVozVoto:
    sesion = SesionVozVoto(fecha=fecha, descripcion=descripcion)
    session.add(sesion)
    await session.flush()
    return sesion


async def obtener(session: AsyncSession, sesion_id: uuid.UUID) -> SesionVozVoto | None:
    return await session.get(SesionVozVoto, sesion_id)


async def listar(session: AsyncSession) -> list[SesionVozVoto]:
    stmt = select(SesionVozVoto).order_by(
        SesionVozVoto.fecha.desc(), SesionVozVoto.creado_en.desc()
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def _miembros(session: AsyncSession) -> list[dict[str, Any]]:
    sql = text(
        """
        SELECT p.id, p.nombres, p.apellidos, p.fecha_nacimiento, p.sexo,
               p.estado_civil, p.area, p.fecha_ingreso,
               rm.estado AS estado_membresia
        FROM personas p
        LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
        WHERE p.es_miembro AND p.fusionada_en_id IS NULL
          AND (rm.estado IS NULL OR rm.estado != 'baja')
        ORDER BY p.apellidos, p.nombres
        """
    )
    result = await session.execute(sql)
    return [dict(row._mapping) for row in result]


async def _fechas_cultos_del_mes(session: AsyncSession, desde: date, hasta: date) -> set[date]:
    sql = text(
        """
        SELECT c.fecha FROM cultos c
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE tc.cuenta_para_membresia AND c.fecha BETWEEN :desde AND :hasta
        """
    )
    result = await session.execute(sql, {"desde": desde, "hasta": hasta})
    return {row[0] for row in result}


async def _asistencias_del_mes(
    session: AsyncSession, desde: date, hasta: date
) -> dict[uuid.UUID, set[date]]:
    sql = text(
        """
        SELECT r.persona_id, c.fecha FROM registros_asistencia r
        JOIN cultos c ON c.id = r.culto_id
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE tc.cuenta_para_membresia AND c.fecha BETWEEN :desde AND :hasta
        """
    )
    result = await session.execute(sql, {"desde": desde, "hasta": hasta})
    asistencias: dict[uuid.UUID, set[date]] = {}
    for row in result:
        asistencias.setdefault(row.persona_id, set()).add(row.fecha)
    return asistencias


async def _ultimas_sesiones_negocios(
    session: AsyncSession, antes_de: date, cantidad: int = 3
) -> list[uuid.UUID]:
    sql = text(
        """
        SELECT c.id FROM cultos c
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE tc.clasificacion = 'sesion_negocios' AND c.fecha < :antes_de
        ORDER BY c.fecha DESC
        LIMIT :cantidad
        """
    )
    result = await session.execute(sql, {"antes_de": antes_de, "cantidad": cantidad})
    return [row[0] for row in result]


async def _asistencias_a_sesiones(
    session: AsyncSession, culto_ids: list[uuid.UUID]
) -> dict[uuid.UUID, int]:
    if not culto_ids:
        return {}
    sql = text(
        """
        SELECT r.persona_id, COUNT(DISTINCT r.culto_id) AS asistencias
        FROM registros_asistencia r
        WHERE r.culto_id = ANY(:culto_ids)
        GROUP BY r.persona_id
        """
    )
    result = await session.execute(sql, {"culto_ids": culto_ids})
    return {row.persona_id: row.asistencias for row in result}


async def evaluar(session: AsyncSession, fecha_sesion: date) -> list[dict[str, Any]]:
    """Evaluacion por hermano para una sesion en `fecha_sesion`. Devuelve
    la lista completa con tiene_voz_voto, motivo y los numeros de la
    regla (cultos requeridos/cumplidos, sesiones asistidas)."""
    mes_desde, mes_hasta = _mes_anterior(fecha_sesion)
    fechas_culto = await _fechas_cultos_del_mes(session, mes_desde, mes_hasta)
    asistencias_mes = await _asistencias_del_mes(session, mes_desde, mes_hasta)
    ultimas_3 = await _ultimas_sesiones_negocios(session, fecha_sesion)
    asistencias_sesiones = await _asistencias_a_sesiones(session, ultimas_3)
    miembros = await _miembros(session)

    evaluacion: list[dict[str, Any]] = []
    for m in miembros:
        persona_id: uuid.UUID = m["id"]
        edad = personas_service.calcular_edad(m["fecha_nacimiento"], fecha_sesion)
        categoria = personas_service.calcular_categoria(
            SimpleNamespace(
                fecha_nacimiento=m["fecha_nacimiento"],
                estado_civil=m["estado_civil"],
                sexo=m["sexo"],
            ),
            fecha_sesion,
        )
        anciano = edad is not None and edad >= EDAD_ANCIANO
        es_nuevo = m["fecha_ingreso"] is not None and m["fecha_ingreso"] >= mes_desde

        cubiertas = await justificaciones_service.fechas_cubiertas(
            session, persona_id, mes_desde, mes_hasta
        )
        cumplidos = len((asistencias_mes.get(persona_id, set()) | cubiertas) & fechas_culto)
        sesiones_asistidas = asistencias_sesiones.get(persona_id, 0)
        requeridos = 0 if anciano else (
            CULTOS_REQUERIDOS_FUERA_BARRIO if m["area"] == "fuera" else CULTOS_REQUERIDOS
        )
        estado = m["estado_membresia"] or "activo"

        tiene = True
        motivos: list[str] = []
        if edad is not None and edad < EDAD_MINIMA:
            tiene = False
            motivos.append("Menor de 15 anos")
        elif estado in ("restauracion", "disciplina"):
            tiene = False
            motivos.append(f"En {estado}")
        elif es_nuevo:
            motivos.append("Miembro nuevo")
        else:
            if sesiones_asistidas < 1:
                tiene = False
                motivos.append("No asistio a las ultimas 3 sesiones de negocios")
            if cumplidos < requeridos:
                tiene = False
                motivos.append("No cumple asistencia a los cultos")

        evaluacion.append(
            {
                "persona_id": str(persona_id),
                "nombres": m["nombres"],
                "apellidos": m["apellidos"],
                "edad": edad,
                "categoria": categoria,
                "tiene_voz_voto": tiene,
                "motivo": "; ".join(motivos),
                "cultos_requeridos": requeridos,
                "cultos_cumplidos": cumplidos,
                "sesiones_asistidas": sesiones_asistidas,
            }
        )
    return evaluacion


async def calcular_elegibles(session: AsyncSession, fecha_sesion: date) -> list[dict[str, str]]:
    evaluacion = await evaluar(session, fecha_sesion)
    return [
        {"persona_id": e["persona_id"], "nombres": e["nombres"], "apellidos": e["apellidos"]}
        for e in evaluacion
        if e["tiene_voz_voto"]
    ]


async def cerrar(session: AsyncSession, sesion_id: uuid.UUID) -> SesionVozVoto:
    """Evalua a todos los miembros y congela el resultado. Una vez
    cerrada, la sesion es inmutable: llamar a cerrar() de nuevo lanza
    ValueError."""
    sesion = await session.get(SesionVozVoto, sesion_id)
    if sesion is None:
        raise ValueError("Sesion no encontrada")
    if sesion.cerrada:
        raise ValueError("La sesion ya esta cerrada; el resultado es inmutable")

    evaluacion = await evaluar(session, sesion.fecha)
    elegibles = [
        {"persona_id": e["persona_id"], "nombres": e["nombres"], "apellidos": e["apellidos"]}
        for e in evaluacion
        if e["tiene_voz_voto"]
    ]
    mes_desde, _ = _mes_anterior(sesion.fecha)
    sesion.resultado = {
        "evaluacion": evaluacion,
        "elegibles": elegibles,
        "total": len(elegibles),
        "total_evaluados": len(evaluacion),
        "mes_evaluado": f"{mes_desde.year}-{mes_desde.month:02d}",
    }
    sesion.cerrada = True
    sesion.cerrada_en = datetime.now(UTC)
    return sesion
