"""What the autoscaler measures before each decision.

- **Backlog** per site queue: ready and unacknowledged messages, from
  RabbitMQ's management API.
- **Seconds per page** per site: the mean time of its page requests in
  the last minutes, from the fetch records.
- **Pages per second of one worker** per kind: tasks finished in the
  last minutes divided by the workers that finished them.
- **Rate limit** per site: the limit of its running crawl (a crawl may
  set its own) or of the site, after the safety margin, as the workers
  apply it.
- **Busy**: whether a worker has a task in progress.

The pipeline pools (`worker-pipeline`, `worker-embed`, decision D-089)
are measured the same way from `pipeline_jobs`; they call no website,
so no rate limit caps them.
"""

from datetime import UTC, datetime, timedelta
from urllib.parse import quote, urlsplit

import httpx
from sqlalchemy import func, select, text

from crawler.autoscaler.decide import SiteLoad
from crawler.core import models as m
from crawler.core.coordination import effective_rate
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.core.sites import SitesConfig, queue_name

WINDOW_SECONDS = 180

# The tables whose rows are jobs that a worker locks (`locked_by`).
JOB_TABLES = {"crawl_tasks": m.CrawlTask, "pipeline_jobs": m.PipelineJob}
# A pipeline pool calls no website: its cap is never the limit.
NO_RATE_LIMIT = 1e6


def backlog_by_queue(settings: Settings, queues: list[str]) -> dict[str, int]:
    broker = urlsplit(settings.broker_url)
    vhost = quote(broker.path.lstrip("/") or "/", safe="")
    counts = {}
    with httpx.Client(
        base_url=settings.rabbitmq_api_url,
        auth=(broker.username or "guest", broker.password or "guest"),
        timeout=5,
    ) as client:
        for name in queues:
            answer = client.get(f"/api/queues/{vhost}/{quote(name, safe='')}")
            if answer.status_code == 404:  # not declared yet: empty
                counts[name] = 0
                continue
            answer.raise_for_status()
            body = answer.json()
            counts[name] = int(body.get("messages_ready", 0)) + int(
                body.get("messages_unacknowledged", 0)
            )
    return counts


def site_loads(settings: Settings, sites: SitesConfig, kind: str) -> list[SiteLoad]:
    """Backlog, rate limit and seconds per page of every site of one kind."""
    keys = sorted(key for key, site in sites.sites.items() if site.fetcher == kind)
    backlog = backlog_by_queue(settings, [queue_name(key) for key in keys])
    with session_scope() as session:
        overrides = dict(
            session.execute(
                text(
                    "SELECT site_key, max(rate_override) FROM crawls "
                    "WHERE status = 'running' GROUP BY site_key"
                )
            ).all()
        )
        timing = dict(
            session.execute(
                text(
                    "SELECT c.site_key, avg(f.duration_ms) / 1000.0 FROM fetches f "
                    "JOIN crawls c ON c.id = f.crawl_id "
                    "WHERE f.purpose = 'page' AND f.fetched_at > now() - make_interval(secs => :w) "
                    "GROUP BY c.site_key"
                ),
                {"w": WINDOW_SECONDS},
            ).all()
        )
    loads = []
    for key in keys:
        site = sites.sites[key]
        configured = overrides.get(key) or site.rate.pages_per_second
        loads.append(
            SiteLoad(
                site=key,
                backlog=backlog[queue_name(key)],
                pages_per_second=effective_rate(configured, None, settings.rate_safety_margin),
                seconds_per_page=float(timing.get(key) or settings.autoscale_default_seconds),
            )
        )
    return loads


# The pipeline jobs that count as work waiting for a pool: the scheduler
# keeps most of a long backlog `pending` (the dispatch cap, P14), so the
# broker's queue shows only a part of it; the database shows all of it.
WAITING = (m.PENDING, m.QUEUED, m.IN_PROGRESS)
# The job kinds behind each pipeline queue a pool reads.
QUEUE_KINDS = {
    "pipeline.index": ["index"],
    "pipeline.embed": ["embed", "query"],
    "pipeline.answer": ["answer", "judge"],
}


def pipeline_backlog(kinds: list[str]) -> int:
    with session_scope() as session:
        return session.scalar(
            select(func.count()).where(
                m.PipelineJob.kind.in_(kinds), m.PipelineJob.state.in_(WAITING)
            )
        )


def pipeline_loads(settings: Settings, queue: str) -> list[SiteLoad]:
    """The backlog of one pipeline queue, as one load without a rate limit.

    It is counted in `pipeline_jobs`, not in the broker: the waiting jobs
    of the queue's kinds (`pipeline.embed` -> `embed`, `query`), each counted once
    even if its message was sent twice.
    """
    backlog = pipeline_backlog(QUEUE_KINDS.get(queue, [queue.removeprefix("pipeline.")]))
    return [
        SiteLoad(
            site=queue,
            backlog=backlog,
            pages_per_second=NO_RATE_LIMIT,
            seconds_per_page=settings.autoscale_default_seconds,
        )
    ]


def rate_per_worker(
    settings: Settings, worker_names: list[str], table: str = "crawl_tasks"
) -> float | None:
    """Jobs one worker finished per second, over the window; None if none did."""
    if not worker_names:
        return None
    model = JOB_TABLES[table]
    since = datetime.now(UTC) - timedelta(seconds=WINDOW_SECONDS)
    with session_scope() as session:
        rows = session.execute(
            select(model.locked_by, func.count())
            .where(
                model.state == m.DONE,
                model.locked_by.in_(worker_names),
                model.state_changed_at > since,
            )
            .group_by(model.locked_by)
        ).all()
    if not rows:
        return None
    return sum(count for _, count in rows) / len(rows) / WINDOW_SECONDS


def busy_workers(worker_names: list[str], table: str = "crawl_tasks") -> set[str]:
    """The workers that have a job in progress right now."""
    if not worker_names:
        return set()
    model = JOB_TABLES[table]
    with session_scope() as session:
        return set(
            session.scalars(
                select(model.locked_by)
                .distinct()
                .where(model.state == m.IN_PROGRESS, model.locked_by.in_(worker_names))
            )
        )
