"""State shared by all workers, kept in Redis.

None of it is a source of truth: everything here can be lost and is
rebuilt or re-learned (data model, section 12).
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache

import redis

from crawler.core.robots import RobotsPolicy
from crawler.core.settings import Settings, get_settings

# One token bucket per host. KEYS[1] = bucket key. ARGV[1] = refill rate
# in tokens per second. Returns "0" when a token was taken, otherwise the
# number of seconds to wait before asking again.
#
# The whole read-refill-take sequence is one script, so two workers can
# never both take the last token. The time comes from the Redis server
# (TIME), not from the worker, so workers whose clocks differ agree. The
# bucket holds one token at most: requests are spaced, never bunched.
RATE_LIMIT_LUA = """
local rate = tonumber(ARGV[1])
local time = redis.call('TIME')
local now = tonumber(time[1]) + tonumber(time[2]) / 1000000
local state = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local tokens = tonumber(state[1])
local at = tonumber(state[2])
if tokens == nil or at == nil then
  tokens = 1
  at = now
end
tokens = math.min(1, tokens + (now - at) * rate)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  wait = (1 - tokens) / rate
end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(1 / rate) + 60)
return tostring(wait)
"""


@lru_cache
def get_redis() -> redis.Redis:
    return redis.Redis.from_url(get_settings().redis_url, decode_responses=True)


def effective_rate(
    configured_rate: float, crawl_delay: float | None, safety_margin: float
) -> float:
    """Pages per second we allow ourselves on a host.

    The slower of our own rate and the site's Crawl-delay, then reduced
    by the safety margin so that the real rate stays under the limit.
    """
    rate = configured_rate
    if crawl_delay is not None and crawl_delay > 0:
        rate = min(rate, 1.0 / crawl_delay)
    return rate * safety_margin


@dataclass
class BreakerDecision:
    allowed: bool
    wait_seconds: float = 0.0
    probe: bool = False


class Coordinator:
    """All Redis operations of the crawl engine."""

    def __init__(self, client: redis.Redis | None = None, settings: Settings | None = None):
        self.redis = client or get_redis()
        self.settings = settings or get_settings()
        self._take_token = self.redis.register_script(RATE_LIMIT_LUA)

    # --- rate limit ---------------------------------------------------

    def take_token(self, origin: str, rate: float) -> float:
        """Take a token for `origin`. Returns 0, or the seconds to wait."""
        return float(self._take_token(keys=[f"bucket:{origin}"], args=[repr(rate)]))

    # --- host pause ---------------------------------------------------

    def pause_host(self, origin: str, seconds: float) -> None:
        """Pause a host for every worker. Never shortens a longer pause."""
        if seconds <= 0:
            return
        key = f"pause:{origin}"
        milliseconds = math.ceil(seconds * 1000)
        if self.redis.pttl(key) < milliseconds:
            self.redis.set(key, "1", px=milliseconds)

    def host_pause_remaining(self, origin: str) -> float:
        remaining = self.redis.pttl(f"pause:{origin}")
        return max(0.0, remaining / 1000) if remaining and remaining > 0 else 0.0

    # --- circuit breaker ----------------------------------------------

    def breaker_check(self, origin: str) -> BreakerDecision:
        """May a request be sent to this host now?"""
        open_for = self.redis.pttl(f"breaker:open:{origin}")
        if open_for and open_for > 0:
            return BreakerDecision(allowed=False, wait_seconds=open_for / 1000)
        if int(self.redis.get(f"breaker:opens:{origin}") or 0) > 0:
            # The cool-down is over: exactly one worker may probe.
            if self.redis.set(f"breaker:probe:{origin}", "1", nx=True, ex=60):
                return BreakerDecision(allowed=True, probe=True)
            return BreakerDecision(allowed=False, wait_seconds=2.0)
        return BreakerDecision(allowed=True)

    def breaker_failure(self, origin: str) -> bool:
        """Count a failure. Returns True if the circuit opened."""
        settings = self.settings
        now_seconds, now_micro = self.redis.time()
        now = now_seconds + now_micro / 1_000_000
        key = f"breaker:failures:{origin}"
        pipe = self.redis.pipeline()
        pipe.zadd(key, {f"{now}:{id(object())}": now})
        pipe.zremrangebyscore(key, 0, now - settings.breaker_window_seconds)
        pipe.zcard(key)
        pipe.expire(key, settings.breaker_window_seconds * 2)
        failures = pipe.execute()[2]

        was_probing = int(self.redis.get(f"breaker:opens:{origin}") or 0) > 0
        if failures >= settings.breaker_failures or was_probing:
            pipe = self.redis.pipeline()
            pipe.set(f"breaker:open:{origin}", "1", ex=settings.breaker_cooldown_seconds)
            pipe.incr(f"breaker:opens:{origin}")
            pipe.expire(f"breaker:opens:{origin}", settings.breaker_cooldown_seconds * 20)
            pipe.delete(key, f"breaker:probe:{origin}")
            pipe.execute()
            return True
        return False

    def breaker_success(self, origin: str) -> None:
        self.redis.delete(
            f"breaker:failures:{origin}", f"breaker:opens:{origin}", f"breaker:probe:{origin}"
        )

    def breaker_opens(self, origin: str) -> int:
        """How often the circuit has opened in a row."""
        return int(self.redis.get(f"breaker:opens:{origin}") or 0)

    # --- robots.txt cache ---------------------------------------------

    def cached_robots(self, origin: str) -> RobotsPolicy | None:
        raw = self.redis.get(f"robots:{origin}")
        return RobotsPolicy.from_cache(json.loads(raw)) if raw else None

    def store_robots(self, origin: str, policy: RobotsPolicy) -> None:
        # A failure is remembered for minutes, a real answer for a day.
        ttl = (
            self.settings.robots_failure_cache_seconds
            if policy.status == "unavailable"
            else self.settings.robots_cache_seconds
        )
        self.redis.set(f"robots:{origin}", json.dumps(policy.to_cache()), ex=ttl)

    def robots_lock(self, origin: str) -> bool:
        """True for the one worker that may fetch robots.txt now."""
        return bool(self.redis.set(f"robots:lock:{origin}", "1", nx=True, ex=30))

    def robots_unlock(self, origin: str) -> None:
        self.redis.delete(f"robots:lock:{origin}")

    # --- seen set -----------------------------------------------------

    def mark_seen(self, crawl_id: int, url_hash: str) -> None:
        """Call only after the result of this URL has been committed."""
        key = f"seen:{crawl_id}"
        self.redis.sadd(key, url_hash)
        self.redis.expire(key, 7 * 86400)

    def is_seen(self, crawl_id: int, url_hash: str) -> bool:
        return bool(self.redis.sismember(f"seen:{crawl_id}", url_hash))

    def seen_count(self, crawl_id: int) -> int:
        return int(self.redis.scard(f"seen:{crawl_id}"))

    # --- worker heartbeats ----------------------------------------------

    def beat(self, worker_name: str) -> None:
        self.redis.set(f"worker:alive:{worker_name}", "1", ex=self.settings.heartbeat_ttl_seconds)

    def is_alive(self, worker_name: str) -> bool:
        return bool(self.redis.exists(f"worker:alive:{worker_name}"))

    def alive_workers(self) -> list[str]:
        prefix = "worker:alive:"
        return sorted(key[len(prefix) :] for key in self.redis.scan_iter(f"{prefix}*"))
