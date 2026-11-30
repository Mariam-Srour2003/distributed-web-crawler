"""The Celery application.

The settings here are the ones the design depends on (architecture,
section 4.4): a job is acknowledged only after it has finished, a worker
holds one message at a time, and nothing is kept in a result backend.
Each worker container runs one process; that is set on the command line
in docker-compose.yml (`--concurrency=1`).
"""

from celery import Celery
from kombu import Queue

from crawler.core.settings import get_settings
from crawler.core.sites import load_sites


def build_app() -> Celery:
    settings = get_settings()
    queue_names = load_sites(settings.sites_file).queue_names

    app = Celery("crawler", broker=settings.broker_url)
    app.conf.update(
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        worker_prefetch_multiplier=1,
        task_ignore_result=True,
        result_backend=None,
        broker_connection_retry_on_startup=True,
        broker_transport_options={"confirm_publish": True},
        task_queues=[Queue(name, durable=True) for name in queue_names],
        task_default_queue=queue_names[0],
        task_create_missing_queues=False,
        task_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        worker_hijack_root_logger=False,
    )
    return app


celery_app = build_app()


@celery_app.task(name="crawler.ping")
def ping(message: str = "pong") -> str:
    """A job that does nothing, used to show that a worker takes jobs."""
    return message
