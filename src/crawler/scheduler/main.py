"""The scheduler process: the only publisher of jobs, and the sweeper.

One instance runs. If it stops, no new job is published and no retry is
released, but nothing is lost: all of it is rows in the database, and
it resumes when the scheduler starts again.
"""

import logging
import signal
import threading
import time

from crawler.core.coordination import Coordinator
from crawler.core.settings import get_settings
from crawler.core.sites import load_sites
from crawler.scheduler import engine

logger = logging.getLogger("crawler.scheduler")


def run(
    stop: threading.Event,
    *,
    publish: engine.Publisher | None = None,
    publish_pipeline: engine.Publisher | None = None,
    max_ticks: int | None = None,
) -> int:
    """Loop until `stop` is set. Returns the number of ticks, for tests."""
    settings = get_settings()
    sites = load_sites(settings.sites_file)
    coordinator = Coordinator()
    # A test that gives its own crawl publisher runs without the pipeline
    # unless it gives a pipeline publisher too.
    if publish_pipeline is None and publish is None:
        publish_pipeline = engine.celery_pipeline_publisher()
    publish = publish or engine.celery_publisher()
    logger.info("scheduler started; queues: %s", ", ".join(sites.queue_names))

    ticks = 0
    last_sweep = 0.0
    while not stop.is_set() and (max_ticks is None or ticks < max_ticks):
        ticks += 1
        try:
            dispatched = engine.dispatch_pending(settings, publish)
            released = engine.release_due_retries(publish)
            if publish_pipeline is not None:
                dispatched += engine.dispatch_pipeline(settings, publish_pipeline)
                released += engine.release_pipeline_retries(publish_pipeline)
            if time.monotonic() - last_sweep >= settings.sweeper_interval_seconds:
                last_sweep = time.monotonic()
                engine.sweep(settings, coordinator, publish)
                if publish_pipeline is not None:
                    engine.sweep_pipeline(settings, coordinator, publish_pipeline)
                engine.fail_blocked_crawls(settings, sites, coordinator)
            finished = engine.finish_crawls(settings)
            if dispatched or released or finished:
                logger.info(
                    "published %d new, %d retries; %d crawl(s) finished",
                    dispatched,
                    released,
                    finished,
                )
        except Exception:
            # A database or broker hiccup must not stop the scheduler.
            logger.exception("scheduler tick failed; trying again")
        stop.wait(settings.scheduler_tick_seconds)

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
