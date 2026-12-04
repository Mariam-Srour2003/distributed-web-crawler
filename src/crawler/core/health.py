"""Checks behind GET /health.

Each check returns a small result and never raises: a dependency that is
down must make the health report say so, not make the endpoint fail.
"""

from dataclasses import dataclass, field

import psycopg
import redis
from kombu import Connection

from crawler.core.settings import Settings


@dataclass
class QueueReport:
    ok: bool
    lengths: dict[str, int] = field(default_factory=dict)
    error: str | None = None

    @property
    def total(self) -> int | None:
        return sum(self.lengths.values()) if self.ok else None


def _libpq_url(database_url: str) -> str:
    """SQLAlchemy writes the driver into the scheme; libpq does not accept it."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def check_postgres(settings: Settings) -> tuple[bool, str | None]:
    try:
        with psycopg.connect(
            _libpq_url(settings.database_url),
            connect_timeout=max(1, int(settings.health_timeout_seconds)),
        ) as connection:
            connection.execute("SELECT 1")
        return True, None
    except Exception as error:
        return False, type(error).__name__


def check_redis(settings: Settings) -> tuple[bool, str | None]:
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=settings.health_timeout_seconds,
            socket_timeout=settings.health_timeout_seconds,
        )
        try:
            client.ping()
        finally:
            client.close()
        return True, None
    except Exception as error:
        return False, type(error).__name__


def check_queues(settings: Settings, queue_names: list[str]) -> QueueReport:
    """Ask RabbitMQ how many messages wait in each site queue."""
    try:
        lengths: dict[str, int] = {}
        with Connection(
            settings.broker_url, connect_timeout=settings.health_timeout_seconds
        ) as connection:
            connection.ensure_connection(max_retries=1)
            channel = connection.channel()
            for name in queue_names:
                try:
                    lengths[name] = channel.queue_declare(queue=name, passive=True).message_count
                except Exception:
                    # A queue that no worker has declared yet is empty, and
                    # a failed passive declare closes the channel.
                    lengths[name] = 0
                    channel = connection.channel()
        return QueueReport(ok=True, lengths=lengths)
    except Exception as error:
        return QueueReport(ok=False, error=type(error).__name__)


def active_workers(settings: Settings) -> list[str]:
    """Names of the workers that are alive right now.

    Read from the heartbeats the workers write to Redis every few
    seconds: the same signal the sweeper uses to decide that a worker is
    gone. Asking every worker over the queue would make each health
    check wait for the slowest answer.
    """
    from crawler.core.coordination import Coordinator

    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=settings.health_timeout_seconds,
            socket_timeout=settings.health_timeout_seconds,
        )
        try:
            return Coordinator(client, settings).alive_workers()
        finally:
            client.close()
    except Exception:
        return []


def autoscaler_state(settings: Settings) -> dict[str, dict]:
    """The autoscaler's last decision per kind of worker, as it recorded it."""
    import json

    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=settings.health_timeout_seconds,
            socket_timeout=settings.health_timeout_seconds,
        )
        try:
            state = {}
            for service in ("worker", "worker-browser"):
                raw = client.get(f"autoscaler:state:{service}")
                if raw:
                    state[service] = json.loads(raw)
            return state
        finally:
            client.close()
    except Exception:
        return {}
