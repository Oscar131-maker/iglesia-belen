"""Interfaz publica del modulo Membresia (M13).

Orquesta la persistencia alrededor de la logica pura de motor.py: carga
el registro vigente, calcula el porcentaje de asistencia a los cultos
oficiales (tipos con `cuenta_para_membresia`) de los ultimos 3 meses
contando los dias justificados como asistidos, arma el
InsumoCalculoEstado, llama a motor.calcular_nuevo_estado y, si cambia,
persiste el nuevo estado y deja rastro en historial_estado_membresia.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.events import DomainEvent, event_bus
from app.modules.justificaciones import service as justificaciones_service
from app.modules.membresia.models import HistorialEstadoMembresia, RegistroMembresia
from app.modules.membresia.motor import (
    EstadoMembresia,
    InsumoCalculoEstado,
    calcular_nuevo_estado,
    categorizar_asistencia,
)


def _hace_tres_meses(fecha: date) -> date:
    anio, mes = fecha.year, fecha.month - 3
    while mes <= 0:
        mes += 12
        anio -= 1
    dia = min(fecha.day, 28)
    return date(anio, mes, dia)


async def obtener_o_crear(session: AsyncSession, persona_id: uuid.UUID) -> RegistroMembresia:
    registro = await session.get(RegistroMembresia, persona_id)
    if registro is None:
        registro = RegistroMembresia(persona_id=persona_id)
        session.add(registro)
        await session.flush()
    return registro


async def _fechas_cultos_oficiales(
    session: AsyncSession, desde: date, hasta: date
) -> set[date]:
    sql = text(
        """
        SELECT c.fecha FROM cultos c
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE tc.cuenta_para_membresia AND c.fecha BETWEEN :desde AND :hasta
        """
    )
    result = await session.execute(sql, {"desde": desde, "hasta": hasta})
    return {row[0] for row in result}


async def _fechas_asistidas(
    session: AsyncSession, persona_id: uuid.UUID, desde: date, hasta: date
) -> set[date]:
    sql = text(
        """
        SELECT DISTINCT c.fecha FROM registros_asistencia r
        JOIN cultos c ON c.id = r.culto_id
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE r.persona_id = :pid AND tc.cuenta_para_membresia
          AND c.fecha BETWEEN :desde AND :hasta
        """
    )
    result = await session.execute(sql, {"pid": persona_id, "desde": desde, "hasta": hasta})
    return {row[0] for row in result}


async def _datos_persona(session: AsyncSession, persona_id: uuid.UUID) -> dict[str, Any] | None:
    sql = text(
        """
        SELECT fecha_nacimiento, fecha_ingreso, es_miembro
        FROM personas WHERE id = :pid AND fusionada_en_id IS NULL
        """
    )
    result = await session.execute(sql, {"pid": persona_id})
    row = result.mappings().first()
    return dict(row) if row else None


async def recalcular_estado_persona(
    session: AsyncSession, persona_id: uuid.UUID, fecha_referencia: date | None = None
) -> RegistroMembresia:
    registro = await obtener_o_crear(session, persona_id)
    fecha_referencia = fecha_referencia or datetime.now(UTC).date()
    desde = _hace_tres_meses(fecha_referencia)

    # --- Datos de asistencia de los ultimos 3 meses ---
    fechas_oficiales = await _fechas_cultos_oficiales(session, desde, fecha_referencia)
    fechas_asistidas = await _fechas_asistidas(session, persona_id, desde, fecha_referencia)
    fechas_justificadas = await justificaciones_service.fechas_cubiertas(
        session, persona_id, desde, fecha_referencia
    )

    # Dias justificados cuentan como asistidos (pag. 4).
    cubiertos = (fechas_asistidas | fechas_justificadas) & fechas_oficiales
    porcentaje: float | None = None
    if fechas_oficiales:
        porcentaje = round(len(cubiertos) / len(fechas_oficiales) * 100, 1)

    # Inasistencias consecutivas: cultos oficiales recientes sin
    # asistencia ni justificacion.
    inasistencias = 0
    for fecha_culto in sorted(fechas_oficiales, reverse=True):
        if fecha_culto in cubiertos:
            break
        inasistencias += 1
    registro.inasistencias_consecutivas = inasistencias

    # --- Exenciones (pag. 4): ancianos y miembros nuevos ---
    datos = await _datos_persona(session, persona_id)
    exento = False
    if datos is not None:
        fecha_nac = datos["fecha_nacimiento"]
        if fecha_nac is not None:
            edad = fecha_referencia.year - fecha_nac.year - (
                (fecha_referencia.month, fecha_referencia.day)
                < (fecha_nac.month, fecha_nac.day)
            )
            exento = edad >= 61
        fecha_ingreso = datos["fecha_ingreso"]
        if fecha_ingreso is not None and fecha_ingreso >= desde:
            exento = True

    insumo = InsumoCalculoEstado(
        miembro_id=str(persona_id),
        estado_actual=EstadoMembresia(registro.estado),
        inasistencias_consecutivas=inasistencias,
        en_proceso_disciplinario=registro.en_proceso_disciplinario,
        en_restauracion=registro.en_restauracion,
        fecha_referencia=fecha_referencia,
        porcentaje_asistencia=porcentaje,
        exento=exento,
    )
    nuevo_estado = calcular_nuevo_estado(insumo)

    registro.porcentaje_asistencia = (
        round(porcentaje) if porcentaje is not None else None
    )
    registro.categoria = (
        categoria.value
        if (categoria := categorizar_asistencia(porcentaje)) is not None
        else None
    )

    if nuevo_estado != insumo.estado_actual:
        session.add(
            HistorialEstadoMembresia(
                persona_id=persona_id,
                estado_anterior=insumo.estado_actual.value,
                estado_nuevo=nuevo_estado.value,
            )
        )
        registro.estado = nuevo_estado.value

    return registro


async def _cambiar_estado_manual(
    session: AsyncSession, persona_id: uuid.UUID, nuevo: EstadoMembresia
) -> RegistroMembresia:
    registro = await obtener_o_crear(session, persona_id)
    if registro.estado != nuevo.value:
        session.add(
            HistorialEstadoMembresia(
                persona_id=persona_id,
                estado_anterior=registro.estado,
                estado_nuevo=nuevo.value,
            )
        )
        registro.estado = nuevo.value
    return registro


async def dar_baja(
    session: AsyncSession, persona_id: uuid.UUID, motivo: str
) -> RegistroMembresia:
    """Pérdida de membresía con motivo según reglamento (catálogo
    "motivo_baja": ausencia, traslado, fallecimiento, retiro, otros)."""
    registro = await _cambiar_estado_manual(session, persona_id, EstadoMembresia.BAJA)
    registro.motivo_baja = motivo
    registro.fecha_baja = datetime.now(UTC).date()
    return registro


async def activar(session: AsyncSession, persona_id: uuid.UUID) -> RegistroMembresia:
    """Reactivación de una membresía dada de baja (pag. 5)."""
    registro = await _cambiar_estado_manual(session, persona_id, EstadoMembresia.ACTIVO)
    registro.motivo_baja = None
    registro.fecha_baja = None
    return registro


async def listar_persona_ids_miembros(session: AsyncSession) -> list[uuid.UUID]:
    """IDs de todas las personas con registro de membresia, para el
    recalculo masivo de Celery Beat (02:00)."""
    result = await session.execute(select(RegistroMembresia.persona_id))
    return list(result.scalars().all())


async def historial(session: AsyncSession, persona_id: uuid.UUID) -> list[HistorialEstadoMembresia]:
    stmt = (
        select(HistorialEstadoMembresia)
        .where(HistorialEstadoMembresia.persona_id == persona_id)
        .order_by(HistorialEstadoMembresia.fecha.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


class RestauracionIniciada(DomainEvent):
    name = "RestauracionIniciada"


async def iniciar_restauracion(session: AsyncSession, persona_id: uuid.UUID) -> RegistroMembresia:
    """Marca a la persona en proceso de restauracion y publica
    RestauracionIniciada (M07 Cargos suspende sus cargos vigentes) dentro
    de la misma transaccion."""
    registro = await obtener_o_crear(session, persona_id)
    registro.en_restauracion = True
    registro.inicio_restauracion = datetime.now(UTC).date()
    registro.fecha_restauracion = None

    await event_bus.publish_sync(
        session, RestauracionIniciada(payload={"persona_id": str(persona_id)})
    )

    return await recalcular_estado_persona(session, persona_id)


async def finalizar_restauracion(session: AsyncSession, persona_id: uuid.UUID) -> RegistroMembresia:
    """Registra la fecha de restauración (pag. 4) y devuelve a la persona
    a la evaluación normal del motor."""
    registro = await obtener_o_crear(session, persona_id)
    registro.en_restauracion = False
    registro.en_proceso_disciplinario = False
    registro.fecha_restauracion = datetime.now(UTC).date()
    return await recalcular_estado_persona(session, persona_id)
