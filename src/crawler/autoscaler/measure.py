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
"""

from urllib.parse import quote, urlsplit

import httpx
from sqlalchemy import text

from crawler.autoscaler.decide import SiteLoad
from crawler.core.coordination import effective_rate
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.core.sites import SitesConfig, queue_name

WINDOW_SECONDS = 180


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


def rate_per_worker(settings: Settings, worker_names: list[str]) -> float | None:
    """Tasks one worker finished per second, over the window; None if none did."""
    if not worker_names:
        return None
    with session_scope() as session:
        rows = session.execute(
            text(
                "SELECT locked_by, count(*) FROM crawl_tasks "
                "WHERE state = 'done' AND locked_by = ANY(:names) "
                "AND state_changed_at > now() - make_interval(secs => :w) GROUP BY locked_by"
            ),
            {"names": worker_names, "w": WINDOW_SECONDS},
        ).all()
    if not rows:
        return None
    return sum(count for _, count in rows) / len(rows) / WINDOW_SECONDS


def busy_workers(worker_names: list[str]) -> set[str]:
    """The workers that have a task in progress right now."""
    if not worker_names:
        return set()
    with session_scope() as session:
        return set(
            session.scalars(
                text(
                    "SELECT DISTINCT locked_by FROM crawl_tasks "
                    "WHERE state = 'in_progress' AND locked_by = ANY(:names)"
                ),
                {"names": worker_names},
            )
        )
