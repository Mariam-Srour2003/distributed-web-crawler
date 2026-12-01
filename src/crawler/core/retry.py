"""What to do with the answer to a fetch, and how long to wait before a retry."""

import random
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Literal

Verdict = Literal[
    "ok",  # 2xx: store the page
    "not_modified",  # 304
    "redirect",  # 301, 302, 303, 307, 308: the target becomes a new task
    "missing",  # 404, 410: the page is gone
    "refused",  # 401, 403: never retried
    "throttled",  # 429, 503: pause the host, then retry
    "retry",  # timeout, connection error, other 5xx
    "client_error",  # other 4xx: retrying cannot help
]

REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})


def classify(status_code: int | None) -> Verdict:
    """`status_code` is None when there was no HTTP answer at all."""
    if status_code is None:
        return "retry"
    if 200 <= status_code < 300:
        return "ok"
    if status_code == 304:
        return "not_modified"
    if status_code in REDIRECT_CODES:
        return "redirect"
    if status_code in (404, 410):
        return "missing"
    if status_code in (401, 403):
        return "refused"
    if status_code in (429, 503):
        return "throttled"
    if status_code >= 500:
        return "retry"
    return "client_error"


def backoff_delay(
    attempts: int,
    *,
    base: float,
    cap: float,
    rng: random.Random | None = None,
) -> float:
    """Exponential backoff with full jitter.

    A random delay between 0 and min(cap, base * 2**attempts). The
    randomness matters: workers that failed together must not all come
    back at the same instant.
    """
    ceiling = min(cap, base * (2 ** max(0, attempts)))
    return (rng or random).uniform(0, ceiling)


def parse_retry_after(value: str | None, *, now: datetime | None = None) -> float | None:
    """Seconds to wait according to a Retry-After header.

    The header holds either a number of seconds or an HTTP date. Returns
    None when it is absent or cannot be read, and never a negative number.
    """
    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    if text.isdigit():
        return float(text)
    try:
        when = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=UTC)
    current = now or datetime.now(UTC)
    return max(0.0, (when - current).total_seconds())


def host_pause(retry_after: float | None, fallback: float, cap: float) -> float:
    """How long the whole host is paused after a 429 or a 503."""
    wanted = retry_after if retry_after is not None else fallback
    return max(0.0, min(wanted, cap))
