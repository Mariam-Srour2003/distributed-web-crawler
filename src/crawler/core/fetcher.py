"""The plain HTTP fetcher, for static sites.

It never follows a redirect by itself. A redirect's target has to pass
the same checks as any new URL (scope, robots.txt, seen set) before it
is fetched, so the worker turns it into a new task instead.
"""

import time
from dataclasses import dataclass, field
from datetime import UTC, datetime

import httpx


@dataclass
class FetchResult:
    url: str
    fetched_at: datetime
    duration_ms: int
    status_code: int | None = None
    headers: dict[str, str] = field(default_factory=dict)
    body: bytes = b""
    request_headers: dict[str, str] = field(default_factory=dict)
    error: str | None = None
    # Set by the browser fetcher when the status of the page alone does
    # not say what happened: not rendered, "not found" shown with status
    # 200, a data request of the page refused or throttled.
    verdict: str | None = None

    @property
    def content_type(self) -> str | None:
        return self.headers.get("content-type")

    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")


def fetch(
    url: str,
    *,
    user_agent: str,
    timeout_seconds: float,
    extra_headers: dict[str, str] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> FetchResult:
    """One GET request. Never raises: an error is part of the result."""
    request_headers = {"User-Agent": user_agent, "Accept": "text/html,*/*;q=0.8"}
    request_headers.update(extra_headers or {})

    started = time.monotonic()
    fetched_at = datetime.now(UTC)
    try:
        with httpx.Client(
            follow_redirects=False,
            timeout=httpx.Timeout(timeout_seconds),
            transport=transport,
        ) as client:
            response = client.get(url, headers=request_headers)
        return FetchResult(
            url=url,
            fetched_at=fetched_at,
            duration_ms=int((time.monotonic() - started) * 1000),
            status_code=response.status_code,
            headers={name.lower(): value for name, value in response.headers.items()},
            body=response.content,
            request_headers=request_headers,
        )
    except httpx.TimeoutException as error:
        message = f"timeout: {type(error).__name__}"
    except httpx.HTTPError as error:
        message = f"connection error: {type(error).__name__}"
    return FetchResult(
        url=url,
        fetched_at=fetched_at,
        duration_ms=int((time.monotonic() - started) * 1000),
        request_headers=request_headers,
        error=message,
    )
