"""Interfaz publica del modulo Reportes (M18).

Agregados de solo lectura via SQL crudo (mismo patron que voz_voto y
asistencia) para alimentar el dashboard principal y los reportes en
pantalla del documento (pag. 10-14).
"""

from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def dashboard(session: AsyncSession) -> dict[str, Any]:
    """Panel principal (pag. 10): conteos de membresia/visitantes y series
    mensuales de los ultimos 12 meses."""

    totales = await session.execute(
        text(
            """
            SELECT
                COUNT(*) FILTER (
                    WHERE es_miembro AND rm.estado = 'activo'
                ) AS miembros_activos,
                COUNT(*) FILTER (
                    WHERE es_miembro AND (rm.estado IS NULL OR rm.estado IN
                        ('inactivo', 'disciplina', 'restauracion'))
                ) AS miembros_inactivos,
                COUNT(*) FILTER (WHERE NOT es_miembro) AS visitantes,
                COUNT(*) FILTER (
                    WHERE es_miembro AND fecha_ingreso >= date_trunc('month', CURRENT_DATE)
                ) AS nuevos_miembros_mes,
                COUNT(*) FILTER (
                    WHERE NOT es_miembro AND creado_en >= date_trunc('month', CURRENT_DATE)
                ) AS nuevos_visitantes_mes
            FROM personas p
            LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
            WHERE p.fusionada_en_id IS NULL
            """
        )
    )
    fila = dict(totales.mappings().one())

    asistencia_mensual = await session.execute(
        text(
            """
            SELECT to_char(date_trunc('month', c.fecha), 'YYYY-MM') AS mes,
                   COUNT(*) AS total
            FROM registros_asistencia r
            JOIN cultos c ON c.id = r.culto_id
            WHERE c.fecha >= date_trunc('month', CURRENT_DATE) - interval '11 months'
            GROUP BY 1
            ORDER BY 1
            """
        )
    )
    serie_mensual = [dict(row._mapping) for row in asistencia_mensual]

    asistencia_por_culto = await session.execute(
        text(
            """
            SELECT tc.nombre AS culto, COUNT(*) AS total
            FROM registros_asistencia r
            JOIN cultos c ON c.id = r.culto_id
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            GROUP BY tc.nombre
            ORDER BY total DESC
            LIMIT 10
            """
        )
    )
    serie_por_culto = [dict(row._mapping) for row in asistencia_por_culto]

    crecimiento = await session.execute(
        text(
            """
            SELECT to_char(date_trunc('month', fecha_ingreso), 'YYYY-MM') AS mes,
                   COUNT(*) AS nuevos
            FROM personas
            WHERE es_miembro AND fusionada_en_id IS NULL AND fecha_ingreso IS NOT NULL
            GROUP BY 1
            ORDER BY 1
            """
        )
    )
    serie_crecimiento = [dict(row._mapping) for row in crecimiento]

    visitantes_mes = await session.execute(
        text(
            """
            SELECT to_char(date_trunc('month', creado_en), 'YYYY-MM') AS mes,
                   COUNT(*) AS total
            FROM personas
            WHERE NOT es_miembro AND fusionada_en_id IS NULL
            GROUP BY 1
            ORDER BY 1
            """
        )
    )
    serie_visitantes = [dict(row._mapping) for row in visitantes_mes]

    promedio = (
        sum(int(r["total"]) for r in serie_mensual) / len(serie_mensual)
        if serie_mensual
        else 0
    )

    return {
        "miembros_activos": fila["miembros_activos"],
        "miembros_inactivos": fila["miembros_inactivos"],
        "visitantes": fila["visitantes"],
        "nuevos_miembros_mes": fila["nuevos_miembros_mes"],
        "nuevos_visitantes_mes": fila["nuevos_visitantes_mes"],
        "promedio_asistencia_mensual": round(promedio, 1),
        "asistencia_por_mes": serie_mensual,
        "asistencia_por_culto": serie_por_culto,
        "crecimiento_membresia": serie_crecimiento,
        "visitantes_por_mes": serie_visitantes,
    }


# ---------------------------------------------------------------------------
# Matrices de reporte (anexos, pag. 12-13) y alertas (pag. 11)
# ---------------------------------------------------------------------------


async def asistencia_membresia_mes(
    session: AsyncSession, anio: int, mes: int
) -> dict[str, Any]:
    """Matriz "REPORTE ASISTENCIA MEMBRESIA POR MES/CULTO" (pag. 8/12):
    una fila por miembro activo y una columna por cada tipo de culto del
    mes (oficiales y no oficiales), mas dias justificados, total y
    porcentaje de cumplimiento sobre los cultos que cuentan."""
    cultos = await session.execute(
        text(
            """
            SELECT c.id, c.fecha, tc.id AS tipo_id, tc.nombre AS tipo_nombre,
                   tc.clasificacion, tc.cuenta_para_membresia, c.sociedad
            FROM cultos c
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND extract(month FROM c.fecha) = :mes
            ORDER BY c.fecha
            """
        ),
        {"anio": anio, "mes": mes},
    )
    cultos_mes = [dict(row._mapping) for row in cultos]

    # Columnas dinamicas: un tipo por nombre (ej. "Oracion", "Doctrina").
    columnas: list[dict[str, Any]] = []
    vistos: set[str] = set()
    for c in cultos_mes:
        if c["tipo_nombre"] not in vistos:
            vistos.add(c["tipo_nombre"])
            columnas.append(
                {
                    "tipo_nombre": c["tipo_nombre"],
                    "clasificacion": c["clasificacion"],
                    "cuenta_para_membresia": c["cuenta_para_membresia"],
                }
            )

    miembros = await session.execute(
        text(
            """
            SELECT p.id, p.nombres, p.apellidos
            FROM personas p
            LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
            WHERE p.es_miembro AND p.fusionada_en_id IS NULL
              AND COALESCE(rm.estado, 'activo') IN ('activo', 'inactivo')
            ORDER BY p.apellidos, p.nombres
            """
        )
    )
    filas = []
    for m in miembros.mappings().all():
        asistencias = await session.execute(
            text(
                """
                SELECT tc.nombre AS tipo_nombre, COUNT(*) AS total
                FROM registros_asistencia r
                JOIN cultos c ON c.id = r.culto_id
                JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
                WHERE r.persona_id = :pid
                  AND extract(year FROM c.fecha) = :anio
                  AND extract(month FROM c.fecha) = :mes
                GROUP BY tc.nombre
                """
            ),
            {"pid": m["id"], "anio": anio, "mes": mes},
        )
        por_culto = {row.tipo_nombre: row.total for row in asistencias}
        justificados = await session.execute(
            text(
                """
                SELECT COUNT(*) FROM cultos c
                JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
                JOIN justificaciones j ON j.persona_id = :pid
                WHERE extract(year FROM c.fecha) = :anio
                  AND extract(month FROM c.fecha) = :mes
                  AND c.fecha BETWEEN j.fecha_desde AND j.fecha_hasta
                  AND tc.cuenta_para_membresia
                  AND NOT EXISTS (
                      SELECT 1 FROM registros_asistencia r
                      WHERE r.culto_id = c.id AND r.persona_id = :pid
                  )
                """
            ),
            {"pid": m["id"], "anio": anio, "mes": mes},
        )
        dias_justificados = justificados.scalar() or 0
        total_oficiales = len({c["id"] for c in cultos_mes if c["cuenta_para_membresia"]})
        asistidas_oficiales = sum(
            por_culto.get(col["tipo_nombre"], 0)
            for col in columnas
            if col["cuenta_para_membresia"]
        )
        cumplimiento = (
            round((asistidas_oficiales + dias_justificados) / total_oficiales * 100, 1)
            if total_oficiales
            else 0
        )
        filas.append(
            {
                "persona_id": m["id"],
                "hermano": f"{m['apellidos']}, {m['nombres']}",
                "por_culto": por_culto,
                "dias_justificados": dias_justificados,
                "total_asistencia": sum(por_culto.values()),
                "porcentaje_cumplimiento": cumplimiento,
            }
        )

    return {
        "anio": anio,
        "mes": mes,
        "cultos": cultos_mes,
        "columnas": columnas,
        "filas": filas,
    }


async def asistencia_membresia_anual(session: AsyncSession, anio: int) -> dict[str, Any]:
    """Matriz hermano x mes del anexo (pag. 12): conteo de cultos
    oficiales por mes para cada miembro, mas cenas del senor y sesiones."""
    sql = text(
        """
        WITH oficiales AS (
            SELECT c.id, extract(month FROM c.fecha)::int AS mes
            FROM cultos c
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND tc.cuenta_para_membresia
        ),
        asist AS (
            SELECT r.persona_id, o.mes, COUNT(*) AS total
            FROM registros_asistencia r JOIN oficiales o ON o.id = r.culto_id
            GROUP BY r.persona_id, o.mes
        ),
        cenas AS (
            SELECT r.persona_id, COUNT(*) AS total
            FROM registros_asistencia r
            JOIN cultos c ON c.id = r.culto_id
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND tc.nombre ILIKE 'Cena%'
            GROUP BY r.persona_id
        ),
        sesiones AS (
            SELECT r.persona_id, COUNT(*) AS total
            FROM registros_asistencia r
            JOIN cultos c ON c.id = r.culto_id
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND tc.clasificacion = 'sesion_negocios'
            GROUP BY r.persona_id
        ),
        especiales AS (
            SELECT r.persona_id, COUNT(*) AS total
            FROM registros_asistencia r
            JOIN cultos c ON c.id = r.culto_id
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND tc.clasificacion IN ('especial', 'sociedad')
            GROUP BY r.persona_id
        )
        SELECT p.id, p.nombres, p.apellidos,
               COALESCE(jsonb_object_agg(a.mes, a.total) FILTER (WHERE a.mes IS NOT NULL), '{}') AS por_mes,
               COALESCE(cn.total, 0) AS cenas,
               COALESCE(s.total, 0) AS sesiones,
               COALESCE(e.total, 0) AS especiales
        FROM personas p
        LEFT JOIN asist a ON a.persona_id = p.id
        LEFT JOIN cenas cn ON cn.persona_id = p.id
        LEFT JOIN sesiones s ON s.persona_id = p.id
        LEFT JOIN especiales e ON e.persona_id = p.id
        LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
        WHERE p.es_miembro AND p.fusionada_en_id IS NULL
          AND COALESCE(rm.estado, 'activo') IN ('activo', 'inactivo')
        GROUP BY p.id, cn.total, s.total, e.total
        ORDER BY p.apellidos, p.nombres
        """
    )
    result = await session.execute(sql, {"anio": anio})
    filas = [
        {
            "persona_id": row.id,
            "hermano": f"{row.apellidos}, {row.nombres}",
            "por_mes": dict(row.por_mes or {}),
            "cenas": row.cenas,
            "sesiones": row.sesiones,
            "especiales": row.especiales,
        }
        for row in result.mappings().all()
    ]

    # Totales oficiales por mes (encabezado de la matriz).
    totales = await session.execute(
        text(
            """
            SELECT extract(month FROM c.fecha)::int AS mes, COUNT(*) AS total
            FROM cultos c
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio AND tc.cuenta_para_membresia
            GROUP BY 1 ORDER BY 1
            """
        ),
        {"anio": anio},
    )
    return {
        "anio": anio,
        "meses": [dict(row._mapping) for row in totales],
        "filas": filas,
    }


async def asistencia_liderazgo(
    session: AsyncSession, anio: int, mes: int
) -> dict[str, Any]:
    """"Asistencia por area de servicio y mes" (pag. 13): personas con
    cargo vigente, su asistencia a cultos oficiales del mes y porcentaje
    de cumplimiento, ordenado de mayor a menor."""
    sql = text(
        """
        WITH oficiales AS (
            SELECT c.id, c.fecha
            FROM cultos c
            JOIN tipos_culto tc ON tc.id = c.tipo_culto_id
            WHERE extract(year FROM c.fecha) = :anio
              AND extract(month FROM c.fecha) = :mes
              AND tc.cuenta_para_membresia
        ),
        lideres AS (
            SELECT a.persona_id,
                   string_agg(DISTINCT tc.nombre, ' / ') AS cargos,
                   string_agg(DISTINCT tc.tipo, ' / ') AS areas
            FROM asignaciones_cargo a
            JOIN tipos_cargo tc ON tc.id = a.tipo_cargo_id
            WHERE a.fecha_fin IS NULL AND NOT a.suspendido
            GROUP BY a.persona_id
        ),
        asist AS (
            SELECT r.persona_id, COUNT(*) AS total
            FROM registros_asistencia r JOIN oficiales o ON o.id = r.culto_id
            GROUP BY r.persona_id
        ),
        justif AS (
            SELECT j.persona_id, COUNT(*) AS total
            FROM justificaciones j
            JOIN oficiales o ON o.fecha BETWEEN j.fecha_desde AND j.fecha_hasta
            GROUP BY j.persona_id
        )
        SELECT p.id, p.nombres, p.apellidos, l.cargos, l.areas,
               COALESCE(a.total, 0) AS asistidas,
               COALESCE(j.total, 0) AS justificados,
               (SELECT COUNT(*) FROM oficiales) AS total_cultos
        FROM lideres l
        JOIN personas p ON p.id = l.persona_id
        LEFT JOIN asist a ON a.persona_id = p.id
        LEFT JOIN justif j ON j.persona_id = p.id
        WHERE p.fusionada_en_id IS NULL
        ORDER BY (COALESCE(a.total, 0) + COALESCE(j.total, 0)) DESC
        """
    )
    result = await session.execute(sql, {"anio": anio, "mes": mes})
    filas = []
    for row in result.mappings().all():
        total = row["total_cultos"] or 0
        cumplidas = row["asistidas"] + row["justificados"]
        filas.append(
            {
                "persona_id": row["id"],
                "hermano": f"{row['apellidos']}, {row['nombres']}",
                "cargos": row["cargos"],
                "areas": row["areas"],
                "asistidas": row["asistidas"],
                "justificados": row["justificados"],
                "total_cultos": total,
                "porcentaje": round(cumplidas / total * 100, 1) if total else 0,
            }
        )
    return {"anio": anio, "mes": mes, "filas": filas}


async def alertas_ausencias(session: AsyncSession, semanas: int = 4) -> dict[str, Any]:
    """Miembros activos sin asistencia registrada en las ultimas N semanas
    (pag. 11). Herramienta de seguimiento pastoral: solo lista, no cambia
    el estado de nadie."""
    sql = text(
        """
        SELECT p.id, p.nombres, p.apellidos, p.telefono,
               MAX(c.fecha) AS ultima_asistencia,
               (CURRENT_DATE - MAX(c.fecha))::int AS dias_sin_asistir
        FROM personas p
        LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
        LEFT JOIN registros_asistencia r ON r.persona_id = p.id
        LEFT JOIN cultos c ON c.id = r.culto_id
        WHERE p.es_miembro AND p.fusionada_en_id IS NULL
          AND COALESCE(rm.estado, 'activo') IN ('activo', 'inactivo')
        GROUP BY p.id
        HAVING MAX(c.fecha) IS NULL
            OR MAX(c.fecha) < CURRENT_DATE - make_interval(weeks => :semanas)
        ORDER BY ultima_asistencia NULLS FIRST
        """
    )
    result = await session.execute(sql, {"semanas": semanas})
    filas = [
        {
            "persona_id": row.id,
            "hermano": f"{row.apellidos}, {row.nombres}",
            "telefono": row.telefono,
            "ultima_asistencia": row.ultima_asistencia,
            "dias_sin_asistir": row.dias_sin_asistir,
        }
        for row in result.mappings().all()
    ]
    return {"semanas": semanas, "total": len(filas), "personas": filas}


async def membresia_resumen(session: AsyncSession) -> dict[str, Any]:
    """Breakdowns de membresia para los reportes de pag. 10."""
    sql = text(
        """
        SELECT
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE rm.estado = 'activo') AS activos,
            COUNT(*) FILTER (WHERE rm.estado = 'inactivo') AS inactivos,
            COUNT(*) FILTER (WHERE rm.estado IN ('disciplina', 'restauracion')) AS en_proceso,
            COUNT(*) FILTER (WHERE rm.estado = 'baja') AS bajas,
            COUNT(*) FILTER (WHERE p.sexo = 'varon') AS varones,
            COUNT(*) FILTER (WHERE p.sexo = 'mujer') AS mujeres,
            COUNT(*) FILTER (
                WHERE p.fecha_ingreso >= date_trunc('year', CURRENT_DATE)
            ) AS nuevos_este_anio
        FROM personas p
        LEFT JOIN registros_membresia rm ON rm.persona_id = p.id
        WHERE p.es_miembro AND p.fusionada_en_id IS NULL
        """
    )
    resumen = dict((await session.execute(sql)).mappings().one())

    por_barrio = await session.execute(
        text(
            """
            SELECT COALESCE(p.barrio, 'Sin barrio') AS barrio, COUNT(*) AS total
            FROM personas p
            WHERE p.es_miembro AND p.fusionada_en_id IS NULL
            GROUP BY 1 ORDER BY 2 DESC
            """
        )
    )
    por_anio = await session.execute(
        text(
            """
            SELECT extract(year FROM p.fecha_ingreso)::int AS anio, COUNT(*) AS total
            FROM personas p
            WHERE p.es_miembro AND p.fusionada_en_id IS NULL
              AND p.fecha_ingreso IS NOT NULL
            GROUP BY 1 ORDER BY 1
            """
        )
    )
    por_sociedad = await session.execute(
        text(
            """
            SELECT COALESCE(
                CASE
                    WHEN EXTRACT(YEAR FROM AGE(p.fecha_nacimiento)) BETWEEN 12 AND 17
                        THEN 'adolescentes'
                    WHEN p.sexo = 'varon' AND p.estado_civil
                        IN ('casado','viudo','divorciado','union_hecho') THEN 'caballeros'
                    WHEN p.sexo = 'mujer' AND p.estado_civil
                        IN ('casado','viudo','divorciado','union_hecho') THEN 'damas'
                    WHEN EXTRACT(YEAR FROM AGE(p.fecha_nacimiento)) <= 30 THEN 'jovenes'
                    WHEN p.sexo = 'varon' THEN 'caballeros'
                    WHEN p.sexo = 'mujer' THEN 'damas'
                    ELSE 'sin_clasificar'
                END, 'sin_clasificar') AS sociedad,
               COUNT(*) AS total
            FROM personas p
            WHERE p.es_miembro AND p.fusionada_en_id IS NULL
            GROUP BY 1 ORDER BY 2 DESC
            """
        )
    )
    por_edad = await session.execute(
        text(
            """
            SELECT CASE
                       WHEN edad IS NULL THEN 'Sin fecha'
                       WHEN edad < 12 THEN 'Niños (0-11)'
                       WHEN edad BETWEEN 12 AND 17 THEN 'Adolescentes (12-17)'
                       WHEN edad BETWEEN 18 AND 30 THEN 'Jóvenes (18-30)'
                       WHEN edad BETWEEN 31 AND 60 THEN 'Adultos (31-60)'
                       ELSE 'Ancianos (61+)'
                   END AS rango,
                   COUNT(*) AS total
            FROM (
                SELECT EXTRACT(YEAR FROM AGE(p.fecha_nacimiento))::int AS edad
                FROM personas p
                WHERE p.es_miembro AND p.fusionada_en_id IS NULL
            ) p
            GROUP BY 1
            ORDER BY 1
            """
        )
    )
    resumen["por_barrio"] = [dict(row._mapping) for row in por_barrio]
    resumen["por_anio_ingreso"] = [dict(row._mapping) for row in por_anio]
    resumen["por_sociedad"] = [dict(row._mapping) for row in por_sociedad]
    resumen["por_edad"] = [dict(row._mapping) for row in por_edad]
    return resumen


async def visitantes_reporte(
    session: AsyncSession, desde: date, hasta: date
) -> dict[str, Any]:
    """Visitantes del periodo: nuevos, recurrentes (mas de 1 asistencia) y
    convertidos a miembros (pag. 10)."""
    sql = text(
        """
        SELECT p.id, p.nombres, p.apellidos, p.creado_en, p.es_miembro,
               COUNT(r.id) AS asistencias
        FROM personas p
        LEFT JOIN registros_asistencia r ON r.persona_id = p.id
        WHERE NOT p.es_miembro AND p.fusionada_en_id IS NULL
          AND p.creado_en::date BETWEEN :desde AND :hasta
        GROUP BY p.id, p.nombres, p.apellidos, p.creado_en, p.es_miembro
        UNION ALL
        SELECT p.id, p.nombres, p.apellidos, p.creado_en, p.es_miembro,
               COUNT(r.id) AS asistencias
        FROM personas p
        LEFT JOIN registros_asistencia r ON r.persona_id = p.id
        WHERE p.es_miembro AND p.fusionada_en_id IS NULL
          AND p.fecha_ingreso BETWEEN :desde AND :hasta
          AND EXISTS (
              SELECT 1 FROM registros_asistencia r0
              WHERE r0.persona_id = p.id AND r0.culto_id IS NOT NULL
          )
        GROUP BY p.id, p.nombres, p.apellidos, p.creado_en, p.es_miembro
        ORDER BY nombres, apellidos
        """
    )
    result = await session.execute(sql, {"desde": desde, "hasta": hasta})
    filas = [
        {
            "persona_id": row.id,
            "nombre": f"{row.nombres} {row.apellidos}",
            "es_miembro": row.es_miembro,
            "asistencias": row.asistencias,
            "recurrente": row.asistencias > 1,
        }
        for row in result.mappings().all()
    ]
    return {
        "desde": str(desde),
        "hasta": str(hasta),
        "filas": filas,
        "totales": {
            "visitantes": sum(1 for f in filas if not f["es_miembro"]),
            "recurrentes": sum(1 for f in filas if f["recurrente"]),
            "convertidos": sum(1 for f in filas if f["es_miembro"]),
        },
    }

