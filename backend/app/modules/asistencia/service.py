"""Interfaz publica del modulo Asistencia / Numeracion (M10).

Usa SEQUENCE nativa de PostgreSQL por tipo de comprobante, asignada en el
INSERT. Nunca calcular MAX()+1 en Python (riesgo de colision concurrente).
"""

from __future__ import annotations

import io
import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.outbox import encolar_evento
from app.modules.asistencia.models import (
    SOCIEDADES_VALIDAS,
    Culto,
    RegistroAsistencia,
    TipoCulto,
)
from app.modules.personas import service as personas_service

NOMBRES_DIA_SEMANA = (
    "Lunes",
    "Martes",
    "Miercoles",
    "Jueves",
    "Viernes",
    "Sabado",
    "Domingo",
)


def nombre_dia_semana(fecha: date) -> str:
    """Nombre del dia de la semana en espanol (sin tildes), usado para
    mostrar el 'Dia (automatico segun la fecha)' que pide el documento de
    requerimientos (pag. 5)."""
    return NOMBRES_DIA_SEMANA[fecha.weekday()]


# ---------------------------------------------------------------------------
# Tipos de culto (catalogo administrable, pag. 10 del documento)
# ---------------------------------------------------------------------------


async def crear_tipo_culto(
    session: AsyncSession,
    nombre: str,
    clasificacion: str,
    dia_semana_oficial: int | None = None,
    cuenta_para_membresia: bool | None = None,
) -> TipoCulto:
    if cuenta_para_membresia is None:
        cuenta_para_membresia = clasificacion == "ordinario"
    tipo = TipoCulto(
        nombre=nombre,
        clasificacion=clasificacion,
        dia_semana_oficial=dia_semana_oficial,
        cuenta_para_membresia=cuenta_para_membresia,
    )
    session.add(tipo)
    await session.flush()
    return tipo


async def listar_tipos_culto(session: AsyncSession, solo_activos: bool = True) -> list[TipoCulto]:
    stmt = select(TipoCulto)
    if solo_activos:
        stmt = stmt.where(TipoCulto.activo.is_(True))
    stmt = stmt.order_by(TipoCulto.nombre)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def actualizar_tipo_culto(
    session: AsyncSession, tipo_culto_id: uuid.UUID, cambios: dict[str, Any]
) -> TipoCulto:
    tipo = await session.get(TipoCulto, tipo_culto_id)
    if tipo is None:
        raise ValueError("Tipo de culto no encontrado")
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(tipo, campo, valor)
    return tipo


# ---------------------------------------------------------------------------
# Cultos
# ---------------------------------------------------------------------------


async def crear_culto(
    session: AsyncSession,
    fecha: date,
    tipo_culto_id: uuid.UUID,
    sociedad: str | None = None,
    observaciones: str | None = None,
) -> Culto:
    tipo = await session.get(TipoCulto, tipo_culto_id)
    if tipo is None:
        raise ValueError("Tipo de culto no encontrado")
    if tipo.clasificacion == "sociedad":
        if sociedad not in SOCIEDADES_VALIDAS:
            raise ValueError(
                f"Para culto de sociedades, 'sociedad' debe ser uno de: {SOCIEDADES_VALIDAS}"
            )
    else:
        sociedad = None

    culto = Culto(
        fecha=fecha, tipo_culto_id=tipo_culto_id, sociedad=sociedad, observaciones=observaciones
    )
    session.add(culto)
    await session.flush()
    return culto


async def actualizar_culto(session: AsyncSession, culto_id: uuid.UUID, cambios: dict[str, Any]) -> Culto:
    culto = await session.get(Culto, culto_id)
    if culto is None:
        raise ValueError("Culto no encontrado")
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(culto, campo, valor)
    return culto


async def eliminar_culto(session: AsyncSession, culto_id: uuid.UUID) -> None:
    culto = await session.get(Culto, culto_id)
    if culto is None:
        raise ValueError("Culto no encontrado")
    await session.delete(culto)


async def obtener_culto(session: AsyncSession, culto_id: uuid.UUID) -> Culto | None:
    return await session.get(Culto, culto_id)


async def listar_cultos(
    session: AsyncSession,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    tipo_culto_id: uuid.UUID | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Listado de cultos con el nombre/clasificacion de su tipo resueltos
    via JOIN (SQL crudo, mismo patron que listar_registros)."""
    condiciones = ["1=1"]
    params: dict[str, Any] = {"limit": limit}
    if fecha_desde is not None:
        condiciones.append("c.fecha >= :fecha_desde")
        params["fecha_desde"] = fecha_desde
    if fecha_hasta is not None:
        condiciones.append("c.fecha <= :fecha_hasta")
        params["fecha_hasta"] = fecha_hasta
    if tipo_culto_id is not None:
        condiciones.append("c.tipo_culto_id = :tipo_culto_id")
        params["tipo_culto_id"] = tipo_culto_id

    sql = text(
        f"""
        SELECT c.id, c.fecha, c.tipo_culto_id, c.sociedad, c.observaciones,
               tc.nombre AS tipo_culto_nombre, tc.clasificacion
        FROM cultos c
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        WHERE {" AND ".join(condiciones)}
        ORDER BY c.fecha DESC, c.creado_en DESC
        LIMIT :limit
        """
    )
    result = await session.execute(sql, params)
    return [dict(row._mapping) for row in result]


# ---------------------------------------------------------------------------
# Registros de asistencia
# ---------------------------------------------------------------------------


async def registrar_asistencia(
    session: AsyncSession,
    culto_id: uuid.UUID,
    persona_id: uuid.UUID | None = None,
    nombres_nuevo: str | None = None,
    apellidos_nuevo: str | None = None,
    observaciones: str | None = None,
) -> RegistroAsistencia:
    """Registra la asistencia de una persona a un culto. Si no se pasa
    `persona_id` (el hermano no aparecio en la busqueda rapida), crea o
    reutiliza una persona-visita a partir del nombre escrito (pag. 5-6 del
    documento). El numero de comprobante lo asigna la SEQUENCE de
    PostgreSQL en el INSERT; `orden_en_culto` es el correlativo local
    dentro de este culto. Encola AsistenciaRegistrada para que M13
    recalcule el estado de membresia."""
    if persona_id is None:
        if not nombres_nuevo or not apellidos_nuevo:
            raise ValueError("Debe indicar persona_id o nombres/apellidos de la persona nueva")
        persona = await personas_service.buscar_o_crear_visita(session, nombres_nuevo, apellidos_nuevo)
        persona_id = persona.id

    conteo_stmt = select(func.count()).select_from(RegistroAsistencia).where(
        RegistroAsistencia.culto_id == culto_id
    )
    orden = (await session.execute(conteo_stmt)).scalar_one() + 1

    registro = RegistroAsistencia(
        culto_id=culto_id,
        persona_id=persona_id,
        orden_en_culto=orden,
        observaciones=observaciones,
    )
    session.add(registro)
    await session.flush()

    await encolar_evento(
        session,
        tipo_evento="AsistenciaRegistrada",
        payload={"miembro_ids": [str(persona_id)]},
    )
    return registro


async def actualizar_registro(
    session: AsyncSession, registro_id: uuid.UUID, cambios: dict[str, Any]
) -> RegistroAsistencia:
    registro = await session.get(RegistroAsistencia, registro_id)
    if registro is None:
        raise ValueError("Registro de asistencia no encontrado")
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(registro, campo, valor)
    return registro


async def eliminar_registro(session: AsyncSession, registro_id: uuid.UUID) -> None:
    registro = await session.get(RegistroAsistencia, registro_id)
    if registro is None:
        raise ValueError("Registro de asistencia no encontrado")
    await session.delete(registro)


async def obtener_por_numero_comprobante(
    session: AsyncSession, numero_comprobante: int
) -> RegistroAsistencia | None:
    stmt = select(RegistroAsistencia).where(
        RegistroAsistencia.numero_comprobante == numero_comprobante
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def listar_registros(
    session: AsyncSession,
    nombre: str | None = None,
    culto_id: uuid.UUID | None = None,
    tipo_culto_id: uuid.UUID | None = None,
    clasificacion: str | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    persona_id: uuid.UUID | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    """Listado consolidado con los filtros pedidos en pag. 6: por nombre de
    hermano, por culto, por tipo de culto, por rango de fecha. Se usa SQL
    crudo (en vez de importar app.modules.personas.models) para respetar
    la regla de import-linter de que un modulo no debe importar el
    models.py de otro (mismo patron que voz_voto.service)."""
    condiciones = ["1=1"]
    params: dict[str, Any] = {"limit": limit}
    if nombre:
        condiciones.append("p.nombre_normalizado ILIKE :nombre")
        params["nombre"] = f"%{personas_service.normalizar_nombre_completo(nombre, '').strip()}%"
    if culto_id is not None:
        condiciones.append("ra.culto_id = :culto_id")
        params["culto_id"] = culto_id
    if tipo_culto_id is not None:
        condiciones.append("c.tipo_culto_id = :tipo_culto_id")
        params["tipo_culto_id"] = tipo_culto_id
    if clasificacion is not None:
        condiciones.append("tc.clasificacion = :clasificacion")
        params["clasificacion"] = clasificacion
    if fecha_desde is not None:
        condiciones.append("c.fecha >= :fecha_desde")
        params["fecha_desde"] = fecha_desde
    if fecha_hasta is not None:
        condiciones.append("c.fecha <= :fecha_hasta")
        params["fecha_hasta"] = fecha_hasta
    if persona_id is not None:
        condiciones.append("ra.persona_id = :persona_id")
        params["persona_id"] = persona_id

    sql = text(
        f"""
        SELECT ra.id, ra.numero_comprobante, ra.orden_en_culto, ra.observaciones,
               ra.culto_id, ra.persona_id, c.fecha, c.sociedad,
               tc.nombre AS tipo_culto_nombre, tc.clasificacion,
               p.nombres, p.apellidos, p.es_miembro
        FROM registros_asistencia ra
        JOIN cultos c ON c.id = ra.culto_id
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        JOIN personas p ON p.id = ra.persona_id
        WHERE {" AND ".join(condiciones)}
        ORDER BY ra.numero_comprobante
        LIMIT :limit
        """
    )
    result = await session.execute(sql, params)
    return [dict(row._mapping) for row in result]


async def obtener_comprobante_detalle(
    session: AsyncSession, numero_comprobante: int
) -> dict[str, Any] | None:
    """Datos resueltos (hermano + culto) de un comprobante, usados para el
    PDF individual. Mismo patron de SQL crudo que `listar_registros`."""
    sql = text(
        """
        SELECT ra.id, ra.numero_comprobante, ra.orden_en_culto, ra.observaciones,
               ra.persona_id,
               c.fecha, c.sociedad, tc.nombre AS tipo_culto_nombre, tc.clasificacion,
               p.nombres, p.apellidos, p.es_miembro
        FROM registros_asistencia ra
        JOIN cultos c ON c.id = ra.culto_id
        JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
        JOIN personas p ON p.id = ra.persona_id
        WHERE ra.numero_comprobante = :numero_comprobante
        """
    )
    result = await session.execute(sql, {"numero_comprobante": numero_comprobante})
    fila = result.first()
    return dict(fila._mapping) if fila else None


async def listar_nombres_unicos(session: AsyncSession) -> list[dict[str, Any]]:
    """Tabla acumulada de nombres unicos del historial de asistencia
    (pag. 6): identifica miembro/visita y los numeros de comprobante en
    que aparece, para el segmento de correcciones (unificar nombres)."""
    sql = text(
        """
        SELECT p.id, p.nombres, p.apellidos, p.es_miembro,
               COUNT(r.id) AS total_registros,
               array_agg(r.numero_comprobante ORDER BY r.numero_comprobante) AS comprobantes,
               MAX(c.fecha) AS ultima_asistencia
        FROM personas p
        JOIN registros_asistencia r ON r.persona_id = p.id
        JOIN cultos c ON c.id = r.culto_id
        WHERE p.fusionada_en_id IS NULL
        GROUP BY p.id
        ORDER BY p.apellidos, p.nombres
        """
    )
    result = await session.execute(sql)
    return [dict(row._mapping) for row in result]


async def exportar_registros_excel(registros: list[dict[str, Any]]) -> bytes:
    """Genera un XLSX en memoria con la tabla de la pag. 6: NumReg, Fecha,
    Hermano, Dia, Tipo de Culto, Observacion."""
    import xlsxwriter

    buffer = io.BytesIO()
    workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
    hoja = workbook.add_worksheet("Asistencia")
    encabezados = ["NumReg", "Fecha", "Hermano", "Dia", "Tipo de Culto", "Observacion"]
    for col, titulo in enumerate(encabezados):
        hoja.write(0, col, titulo)
    for fila, registro in enumerate(registros, start=1):
        hoja.write(fila, 0, registro["numero_comprobante"])
        hoja.write(fila, 1, str(registro["fecha"]))
        hoja.write(fila, 2, f"{registro['nombres']} {registro['apellidos']}")
        hoja.write(fila, 3, nombre_dia_semana(registro["fecha"]))
        hoja.write(fila, 4, registro["tipo_culto_nombre"])
        hoja.write(fila, 5, registro["observaciones"] or "")
    workbook.close()
    return buffer.getvalue()


def comprobante_campos(comprobante: dict[str, Any]) -> list[tuple[str, str]]:
    """Pares etiqueta/valor del comprobante individual; el router los
    renderiza a PDF con fpdf2 (app.core.pdf)."""
    return [
        ("Hermano", f"{comprobante['nombres']} {comprobante['apellidos']}"),
        ("Culto", str(comprobante["tipo_culto_nombre"])),
        ("Fecha", f"{comprobante['fecha']} ({nombre_dia_semana(comprobante['fecha'])})"),
        ("Observaciones", str(comprobante["observaciones"] or "-")),
    ]


async def reasignar_persona(
    session: AsyncSession, persona_origen_id: uuid.UUID, persona_destino_id: uuid.UUID
) -> None:
    """Reasigna los registros de asistencia de persona_origen a
    persona_destino. Invocado por el handler sincrono de
    PersonasFusionadas (ver events.py) dentro de la misma transaccion."""
    stmt = select(RegistroAsistencia).where(RegistroAsistencia.persona_id == persona_origen_id)
    result = await session.execute(stmt)
    for registro in result.scalars():
        registro.persona_id = persona_destino_id
