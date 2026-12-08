"""The job a worker runs for one task (architecture, sections 4 and 5).

Order of events:

1. Claim the task with one conditional update. A message for a task that
   is not `queued` is dropped: it is a duplicate, or the task is waiting
   for a retry, or it is finished.
2. Check robots.txt, the host pause and the circuit breaker.
3. Take a token from the host's bucket, then fetch.
4. Write everything in one transaction that first checks the lock token:
   the fetch, the raw body, the page, the new tasks and the task's final
   state. Only after the commit is the URL added to the seen set.

Every way out of this function leaves the task in a state from which the
scheduler or an admin can move it on. Leaving through a pause or a retry
is a "controlled exit" and resets `unfinished_deliveries`; only a worker
that dies or freezes leaves that counter raised.

The steps live in `crawler.worker.crawl` and the lifecycle shared by
every kind of job in `crawler.jobs.lifecycle` (P11, decision D-080).
This module keeps the entry point and the names it always had.
"""

import logging

from celery.exceptions import SoftTimeLimitExceeded

from crawler.core.coordination import Coordinator
from crawler.core.settings import get_settings
from crawler.worker.crawl.outcome import follow_redirect as _follow_redirect
from crawler.worker.crawl.outcome import handle as _handle
from crawler.worker.crawl.outcome import redirects_to_not_found as _redirects_to_not_found
from crawler.worker.crawl.politeness import ROBOTS_BUSY_SECONDS, ROBOTS_RETRY_SECONDS
from crawler.worker.crawl.politeness import allowed_for_page as _allowed_for_page
from crawler.worker.crawl.run import process as _process
from crawler.worker.crawl.task import Claimed, LostLock
from crawler.worker.crawl.task import claim as _claim
from crawler.worker.crawl.task import defer as _defer
from crawler.worker.crawl.task import kill as _kill
from crawler.worker.crawl.task import locked_task as _locked_task
from crawler.worker.crawl.task import release as _release
from crawler.worker.crawl.task import retry as _retry

__all__ = [
    "ROBOTS_BUSY_SECONDS",
    "ROBOTS_RETRY_SECONDS",
    "Claimed",
    "LostLock",
    "_allowed_for_page",
    "_claim",
    "_defer",
    "_follow_redirect",
    "_handle",
    "_kill",
    "_locked_task",
    "_process",
    "_redirects_to_not_found",
    "_release",
    "_retry",
    "run",
]

logger = logging.getLogger("crawler.worker.job")


def run(task_id: int, worker_name: str) -> str:
    """Process one task. Returns a short word saying how it ended."""
    settings = get_settings()
    coordinator = Coordinator()
    claimed = _claim(task_id, worker_name)
    if claimed is None:
        return "dropped"
    try:
        return _process(claimed, settings, coordinator)
    except LostLock:
        logger.warning("task %s: lock lost, result discarded", task_id)
        return "lost-lock"
    except SoftTimeLimitExceeded:
        return _retry(claimed, settings, "time limit reached", pause=0.0)
    except Exception as error:
        # Nothing may leave a task `in_progress`: an error that was not
        # foreseen counts as a failed attempt and is retried, and after
        # the last attempt the URL goes to the dead-letter list with it.
        logger.exception("task %s: unexpected error", task_id)
        try:
            return _retry(claimed, settings, f"unexpected error: {type(error).__name__}", 0.0)
        except LostLock:
            return "lost-lock"
