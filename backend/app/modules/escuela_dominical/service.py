"""Interfaz publica del modulo Escuela Dominical (M-ED).

Acumulacion independiente de la asistencia a cultos regulares (M10): usa su
propia SEQUENCE de numero de comprobante y no debe influir en el motor de
estado de membresia (M13). Usa SQL crudo para leer datos de `personas` en
vez de importar su `models.py`, respetando la regla de import-linter de
que un modulo solo expone su `service.py` (mismo patron que
`app.modules.voz_voto.service` y `app.modules.asistencia.service`).
"""

from __future__ import annotations

import io
import uuid
from datetime import date
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.escuela_dominical.models import (
    TIEMPOS_ED,
    ClaseEscuelaDominical,
    RegistroEscuelaDominical,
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
    return NOMBRES_DIA_SEMANA[fecha.weekday()]


# ---------------------------------------------------------------------------
# Clases (catalogo)
# ---------------------------------------------------------------------------


async def crear_clase(session: AsyncSession, nombre: str) -> ClaseEscuelaDominical:
    clase = ClaseEscuelaDominical(nombre=nombre)
    session.add(clase)
    await session.flush()
    return clase


async def listar_clases(
    session: AsyncSession, solo_activas: bool = True
) -> list[ClaseEscuelaDominical]:
    stmt = select(ClaseEscuelaDominical)
    if solo_activas:
        stmt = stmt.where(ClaseEscuelaDominical.activo.is_(True))
    stmt = stmt.order_by(ClaseEscuelaDominical.nombre)
    result = await session.execute(stmt)
    return list(result.scalars().all())


# ---------------------------------------------------------------------------
# Registros
# ---------------------------------------------------------------------------


async def registrar(
    session: AsyncSession,
    fecha: date,
    tiempo: str,
    clase_id: uuid.UUID,
    persona_id: uuid.UUID | None = None,
    nombres_nuevo: str | None = None,
    apellidos_nuevo: str | None = None,
    capitulos_leidos: int = 0,
    biblia: bool = False,
    personas_evangelizadas: int = 0,
    observaciones: str | None = None,
) -> RegistroEscuelaDominical:
    if tiempo not in TIEMPOS_ED:
        raise ValueError(f"tiempo debe ser uno de: {TIEMPOS_ED}")

    if persona_id is None:
        if not nombres_nuevo or not apellidos_nuevo:
            raise ValueError("Debe indicar persona_id o nombres/apellidos de la persona nueva")
        persona = await personas_service.buscar_o_crear_visita(session, nombres_nuevo, apellidos_nuevo)
        persona_id = persona.id

    conteo_stmt = (
        select(func.count())
        .select_from(RegistroEscuelaDominical)
        .where(RegistroEscuelaDominical.fecha == fecha, RegistroEscuelaDominical.tiempo == tiempo)
    )
    orden = (await session.execute(conteo_stmt)).scalar_one() + 1

    registro = RegistroEscuelaDominical(
        fecha=fecha,
        tiempo=tiempo,
        clase_id=clase_id,
        persona_id=persona_id,
        orden_en_sesion=orden,
        capitulos_leidos=capitulos_leidos,
        biblia=biblia,
        personas_evangelizadas=personas_evangelizadas,
        observaciones=observaciones,
    )
    session.add(registro)
    await session.flush()
    return registro


async def actualizar_registro(
    session: AsyncSession, registro_id: uuid.UUID, cambios: dict[str, Any]
) -> RegistroEscuelaDominical:
    registro = await session.get(RegistroEscuelaDominical, registro_id)
    if registro is None:
        raise ValueError("Registro de Escuela Dominical no encontrado")
    for campo, valor in cambios.items():
        if valor is not None:
            setattr(registro, campo, valor)
    return registro


async def eliminar_registro(session: AsyncSession, registro_id: uuid.UUID) -> None:
    registro = await session.get(RegistroEscuelaDominical, registro_id)
    if registro is None:
        raise ValueError("Registro de Escuela Dominical no encontrado")
    await session.delete(registro)


async def listar_registros(
    session: AsyncSession,
    nombre: str | None = None,
    tiempo: str | None = None,
    clase_id: uuid.UUID | None = None,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    persona_id: uuid.UUID | None = None,
    limit: int = 200,
) -> list[dict[str, Any]]:
    condiciones = ["1=1"]
    params: dict[str, Any] = {"limit": limit}
    if nombre:
        condiciones.append("p.nombre_normalizado ILIKE :nombre")
        params["nombre"] = f"%{personas_service.normalizar_nombre_completo(nombre, '').strip()}%"
    if tiempo:
        condiciones.append("r.tiempo = :tiempo")
        params["tiempo"] = tiempo
    if clase_id is not None:
        condiciones.append("r.clase_id = :clase_id")
        params["clase_id"] = clase_id
    if fecha_desde is not None:
        condiciones.append("r.fecha >= :fecha_desde")
        params["fecha_desde"] = fecha_desde
    if fecha_hasta is not None:
        condiciones.append("r.fecha <= :fecha_hasta")
        params["fecha_hasta"] = fecha_hasta
    if persona_id is not None:
        condiciones.append("r.persona_id = :persona_id")
        params["persona_id"] = persona_id

    sql = text(
        f"""
        SELECT r.id, r.numero_comprobante, r.orden_en_sesion, r.fecha, r.tiempo,
               r.capitulos_leidos, r.biblia, r.personas_evangelizadas, r.observaciones,
               r.persona_id,
               c.nombre AS clase_nombre, p.nombres, p.apellidos, p.es_miembro
        FROM registros_escuela_dominical r
        JOIN clases_escuela_dominical c ON c.id = r.clase_id
        JOIN personas p ON p.id = r.persona_id
        WHERE {" AND ".join(condiciones)}
        ORDER BY r.numero_comprobante
        LIMIT :limit
        """
    )
    result = await session.execute(sql, params)
    return [dict(row._mapping) for row in result]


async def obtener_comprobante_detalle(
    session: AsyncSession, numero_comprobante: int
) -> dict[str, Any] | None:
    sql = text(
        """
        SELECT r.numero_comprobante, r.orden_en_sesion, r.fecha, r.tiempo,
               r.capitulos_leidos, r.biblia, r.personas_evangelizadas, r.observaciones,
               c.nombre AS clase_nombre, p.nombres, p.apellidos, p.es_miembro
        FROM registros_escuela_dominical r
        JOIN clases_escuela_dominical c ON c.id = r.clase_id
        JOIN personas p ON p.id = r.persona_id
        WHERE r.numero_comprobante = :numero_comprobante
        """
    )
    result = await session.execute(sql, {"numero_comprobante": numero_comprobante})
    fila = result.first()
    return dict(fila._mapping) if fila else None


async def reporte_mensual(session: AsyncSession, anio: int, mes: int) -> list[dict[str, Any]]:
    """Asistencia total del mes desglosada por tiempo y clase, mas
    capitulos/biblias/evangelizados agregados (pag. 7 del documento)."""
    sql = text(
        """
        SELECT c.nombre AS clase_nombre, r.tiempo,
               COUNT(*) AS total_asistencia,
               SUM(r.capitulos_leidos) AS total_capitulos,
               SUM(CASE WHEN r.biblia THEN 1 ELSE 0 END) AS total_con_biblia,
               SUM(r.personas_evangelizadas) AS total_evangelizados
        FROM registros_escuela_dominical r
        JOIN clases_escuela_dominical c ON c.id = r.clase_id
        WHERE EXTRACT(YEAR FROM r.fecha) = :anio AND EXTRACT(MONTH FROM r.fecha) = :mes
        GROUP BY c.nombre, r.tiempo
        ORDER BY c.nombre, r.tiempo
        """
    )
    result = await session.execute(sql, {"anio": anio, "mes": mes})
    return [dict(row._mapping) for row in result]


async def exportar_registros_excel(registros: list[dict[str, Any]]) -> bytes:
    import xlsxwriter

    buffer = io.BytesIO()
    workbook = xlsxwriter.Workbook(buffer, {"in_memory": True})
    hoja = workbook.add_worksheet("Escuela Dominical")
    encabezados = [
        "NumReg",
        "Fecha",
        "Tiempo ED",
        "Clase",
        "Hermano",
        "Capitulos Leidos",
        "Biblia",
        "Personas Evangelizadas",
        "Observacion",
    ]
    for col, titulo in enumerate(encabezados):
        hoja.write(0, col, titulo)
    for fila, registro in enumerate(registros, start=1):
        hoja.write(fila, 0, registro["numero_comprobante"])
        hoja.write(fila, 1, str(registro["fecha"]))
        hoja.write(fila, 2, registro["tiempo"])
        hoja.write(fila, 3, registro["clase_nombre"])
        hoja.write(fila, 4, f"{registro['nombres']} {registro['apellidos']}")
        hoja.write(fila, 5, registro["capitulos_leidos"])
        hoja.write(fila, 6, "SI" if registro["biblia"] else "NO")
        hoja.write(fila, 7, registro["personas_evangelizadas"])
        hoja.write(fila, 8, registro["observaciones"] or "")
    workbook.close()
    return buffer.getvalue()


def comprobante_campos(comprobante: dict[str, Any]) -> list[tuple[str, str]]:
    """Pares etiqueta/valor del comprobante de ED; el router los
    renderiza a PDF con fpdf2 (app.core.pdf)."""
    return [
        ("Hermano", f"{comprobante['nombres']} {comprobante['apellidos']}"),
        ("Fecha", f"{comprobante['fecha']} ({nombre_dia_semana(comprobante['fecha'])})"),
        ("Tiempo", str(comprobante["tiempo"])),
        ("Clase", str(comprobante["clase_nombre"])),
        ("Capitulos leidos", str(comprobante["capitulos_leidos"])),
        ("Biblia", "SI" if comprobante["biblia"] else "NO"),
        ("Personas evangelizadas", str(comprobante["personas_evangelizadas"])),
        ("Observaciones", str(comprobante["observaciones"] or "-")),
    ]


async def reasignar_persona(
    session: AsyncSession, persona_origen_id: uuid.UUID, persona_destino_id: uuid.UUID
) -> None:
    """Reasigna los registros de ED de persona_origen a persona_destino.
    Invocado por el handler sincrono de PersonasFusionadas (ver events.py)
    dentro de la misma transaccion de fusion."""
    stmt = select(RegistroEscuelaDominical).where(
        RegistroEscuelaDominical.persona_id == persona_origen_id
    )
    result = await session.execute(stmt)
    for registro in result.scalars():
        registro.persona_id = persona_destino_id
