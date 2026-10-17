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
