"""The Celery application.

The settings here are the ones the design depends on (architecture,
section 4.4): a job is acknowledged only after it has finished, a worker
holds one message at a time, and nothing is kept in a result backend.
Each worker container runs one process; that is set where the worker is
started (`crawler.worker.__main__`).
"""

import contextlib
import threading

from celery import Celery, signals
from kombu import Queue

from crawler.core.settings import get_settings
from crawler.core.sites import load_sites

# The queues of the Phase 2 pipeline (decision D-089), one per job kind.
PIPELINE_QUEUES = (
    "pipeline.index",
    "pipeline.embed",
    "pipeline.query",
    "pipeline.answer",
    "pipeline.judge",
    "pipeline.extract",
)


def build_app() -> Celery:
    settings = get_settings()
    queue_names = load_sites(settings.sites_file).queue_names + list(PIPELINE_QUEUES)

    # One extraction or one answer is up to two slow model calls (P16).
    by_role = {
        "extract": (
            settings.extract_soft_time_limit_seconds,
            settings.extract_hard_time_limit_seconds,
        ),
        "answer": (
            settings.answer_soft_time_limit_seconds,
            settings.answer_hard_time_limit_seconds,
        ),
    }
    soft_limit, hard_limit = by_role.get(
        settings.worker_role,
        (settings.task_soft_time_limit_seconds, settings.task_hard_time_limit_seconds),
    )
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
        task_soft_time_limit=soft_limit,
        task_time_limit=hard_limit,
    )
    return app


celery_app = build_app()


@celery_app.task(name="crawler.ping")
def ping(message: str = "pong") -> str:
    """A job that does nothing, used to show that a worker takes jobs."""
    return message


@celery_app.task(name="crawler.process_task", bind=True)
def process_task(self, task_id: int) -> str:
    """Fetch and store the page of one task (see `crawler.worker.job`)."""
    from crawler.worker.job import run

    return run(task_id, self.request.hostname)


@celery_app.task(name="crawler.pipeline_job", bind=True)
def pipeline_job(self, job_id: int) -> str:
    """Run one pipeline job: index or embed (see `crawler.pipeline.run`)."""
    from crawler.pipeline.run import run

    return run(job_id, self.request.hostname)


@signals.worker_ready.connect
def start_heartbeat(sender, **_) -> None:
    """Tell the others that this worker is alive, every few seconds.

    The sweeper gives a task back to the queue when the worker that holds
    it has no heartbeat. A killed container stops beating; its key
    expires by itself.
    """
    from crawler.core.coordination import Coordinator

    settings = get_settings()
    worker_name = sender.hostname
    coordinator = Coordinator()

    def beat() -> None:
        while True:
            # Redis may be away for a moment; the next beat tries again.
            with contextlib.suppress(Exception):
                coordinator.beat(worker_name)
            threading.Event().wait(settings.heartbeat_interval_seconds)

    coordinator.beat(worker_name)
    threading.Thread(target=beat, name="heartbeat", daemon=True).start()
