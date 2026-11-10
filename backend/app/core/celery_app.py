from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "iglesia_belen",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.core.outbox_worker",
        "app.modules.membresia.tasks",
        "app.modules.reportes.tasks",
        "app.modules.documentos.tasks",
    ],
)

celery_app.conf.update(
    timezone=settings.timezone,
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    # El host de Railway reporta ~32 vCPUs: con el pool "prefork" por
    # defecto Celery lanzaba un proceso hijo por CPU (ForkPoolWorker-33+),
    # cada uno con toda la app importada (~3 GB de RAM total). Con
    # threads el worker es un solo proceso con 4 hilos: suficiente para
    # la carga de tareas de este sistema (outbox cada 15s, refresh de
    # vistas cada 5min y recalculos nocturnos).
    worker_pool="threads",
    worker_concurrency=4,
    # Nada consume los resultados de las tareas (se despachan con
    # send_task fire-and-forget). Guardarlos escribia en Redis cada 15s
    # y gatillaba un RDB save por minuto en vano.
    task_ignore_result=True,
)

celery_app.conf.beat_schedule = {
    "recalcular-estados-diario": {
        "task": "app.modules.membresia.tasks.recalcular_todos",
        "schedule": crontab(hour=2, minute=0),
    },
    "procesar-outbox": {
        "task": "app.core.outbox_worker.procesar_pendientes",
        "schedule": 15.0,
    },
    "refresh-vistas-materializadas": {
        "task": "app.modules.reportes.tasks.refresh_vistas_materializadas",
        "schedule": 300.0,
    },
}
