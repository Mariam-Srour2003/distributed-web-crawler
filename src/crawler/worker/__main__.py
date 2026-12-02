"""Starts one worker: `python -m crawler.worker`.

The arguments are built here, not in docker-compose.yml, so that the two
that the design depends on cannot be dropped by a change to the compose
file: one process per container, and one message at a time.
"""

import socket

from crawler.core.settings import get_settings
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


def main() -> None:
    settings = get_settings()
    queue_names = load_sites(settings.sites_file).queue_names_for(settings.worker_fetcher)
    celery_app.worker_main(worker_arguments(socket.gethostname(), queue_names))


if __name__ == "__main__":
    main()
