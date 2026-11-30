"""The scheduler process.

In this phase it only starts, logs that it is alive and stops cleanly.
Publishing jobs, the sweeper and the retry clock are added with the
queue logic (architecture, sections 4.2 and 4.6).
"""

import logging
import signal
import threading

from crawler.core.settings import get_settings
from crawler.core.sites import load_sites

logger = logging.getLogger("crawler.scheduler")

TICK_SECONDS = 30.0


def run(stop: threading.Event, tick_seconds: float = TICK_SECONDS) -> int:
    """Loop until `stop` is set. Returns the number of ticks, for tests."""
    settings = get_settings()
    queues = load_sites(settings.sites_file).queue_names
    logger.info("scheduler started; queues: %s", ", ".join(queues))

    ticks = 0
    while not stop.is_set():
        ticks += 1
        logger.info("scheduler alive (tick %d); nothing to schedule yet", ticks)
        stop.wait(tick_seconds)

    logger.info("scheduler stopped")
    return ticks


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    stop = threading.Event()
    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: stop.set())
    run(stop)


if __name__ == "__main__":
    main()
