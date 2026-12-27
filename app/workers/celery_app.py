
from celery import Celery

from app.core.config import settings


celery_app = Celery(
    "leadpilot",
    broker=settings.redis_url,
    backend=settings.redis_result_backend_url,
    include=["app.workers.tasks"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True
)
