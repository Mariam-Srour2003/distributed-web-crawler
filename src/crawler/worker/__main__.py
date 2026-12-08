"""Starts one worker: `python -m crawler.worker`.

The arguments are built here, not in docker-compose.yml, so that the two
that the design depends on cannot be dropped by a change to the compose
file: one process per container, and one message at a time.
"""

import socket

from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites
from crawler.worker.app import celery_app


def worker_arguments(hostname: str, queue_names: list[str]) -> list[str]:
    return [
        "worker",
        "--concurrency=1",
        "--prefetch-multiplier=1",
        f"--queues={','.join(queue_names)}",
        f"--hostname=worker@{hostname}",
        "--loglevel=INFO",
    ]


def queues_for(settings: Settings) -> list[str]:
    """A crawl worker reads its fetcher's site queues; a pipeline worker one kind."""
    if settings.worker_role == "pipeline":
        return ["pipeline.index"]
    if settings.worker_role == "embed":
        # Query vectors are short and a search waits for them (D-091).
        return ["pipeline.embed", "pipeline.query"]
    if settings.worker_role == "answer":
        # The evaluation's judge uses the same model (P15).
        return ["pipeline.answer", "pipeline.judge"]
    if settings.worker_role == "extract":
        # The graph's extraction (P16): long jobs, their own pool.
        return ["pipeline.extract"]
    return load_sites(settings.sites_file).queue_names_for(settings.worker_fetcher)


def main() -> None:
    settings = get_settings()
    queue_names = queues_for(settings)
    celery_app.worker_main(worker_arguments(socket.gethostname(), queue_names))


if __name__ == "__main__":
    main()
