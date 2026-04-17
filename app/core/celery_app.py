from celery import Celery

from app.core.config import settings


celery = Celery(
    "lex_case_worker",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.search_tasks"]
)

celery.conf.task_routes = {
    "app.tasks.search_tasks.process_search_task": {"queue": "search_queue"},
}