from celery import Celery
from core.config import get_config

settings = get_config()

celery_app = Celery(
    "datapilot",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["workers.document_tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content = ["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "workers.document_tasks.process_document": {
            "queue": "document_processing",
        },
    },

)
