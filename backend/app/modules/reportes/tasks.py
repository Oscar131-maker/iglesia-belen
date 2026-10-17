"""Tareas Celery del modulo Reportes (M18).

refresh_vistas_materializadas: ejecuta REFRESH MATERIALIZED VIEW
CONCURRENTLY con debounce (maximo cada 5 min), disparada por Celery Beat.
"""

from __future__ import annotations

from app.core.celery_app import celery_app


@celery_app.task(name="app.modules.reportes.tasks.refresh_vistas_materializadas")
def refresh_vistas_materializadas() -> None:
    # TODO: ejecutar REFRESH MATERIALIZED VIEW CONCURRENTLY sobre cada vista
    # de reportes, con un flag/lock para respetar el debounce de 5 minutos.
    pass
