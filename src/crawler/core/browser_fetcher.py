"""The browser fetcher, for sites that draw their content with JavaScript.

One call is one page load in a headless Chromium: the shell, its scripts
and the data requests the page makes by itself, exactly as for a
visitor. The crawler never calls a site's data service on its own.

**Proof of rendering.** There is no fixed waiting time. The site's
configuration names, per page type, what must be on the page before it
counts as rendered: an element that holds the listing's data (not the
page frame), and the values that must not be empty (price, area,
rooms). A page that does not get there before the timeout has failed
and is retried. An empty shell is never returned as content.

**The page's own requests.** Their answers are observed. A 429, a 503,
a 401, a 403 or a 5xx on a data request is reported like the same
status on the page itself, so that the host is paused and the task is
retried.

Playwright is imported inside the function: only the browser worker
image contains it.
"""

import time
from collections.abc import Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit

from crawler.core.fetcher import FetchResult
from crawler.core.retry import classify
from crawler.core.sites import RenderRule

# Never needed to read a listing, and heavy for the site to serve.
BLOCKED_RESOURCES = frozenset({"image", "media", "font"})
DATA_REQUESTS = frozenset({"xhr", "fetch"})
POLL_MILLISECONDS = 250

# Runs in the page. Returns "not_found", "content", or what is missing.
RENDER_STATE = """
(rule) => {
  if (rule.not_found && document.querySelector(rule.not_found)) return "not_found";
  if (!document.querySelector(rule.wait_for)) return "missing: " + rule.wait_for;
  for (const selector of rule.filled) {
    const element = document.querySelector(selector);
    if (!element) return "missing: " + selector;
    if (!element.textContent.trim()) return "empty: " + selector;
  }
  return "content";
}
"""


def failed_data_status(status: int) -> bool:
    """Is this answer to a data request a failure of the page load?"""
    return classify(status) in ("throttled", "refused", "retry")


def browser_fetch(
    url: str,
    *,
    user_agent: str,
    rule: RenderRule,
    hosts: set[str],
    may_request: Callable[[str], bool] | None = None,
) -> FetchResult:
    """Load one page and return its rendered HTML. Never raises.

    `hosts` are the only hosts the page may talk to: the site's own and
    the data hosts named in its configuration. `may_request` says
    whether robots.txt allows a URL; a request it refuses is not sent.
    """
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    request_headers = {"User-Agent": user_agent}
    started = time.monotonic()
    fetched_at = datetime.now(UTC)
    timeout_ms = rule.timeout_seconds * 1000
    failed: list[tuple[int, dict[str, str], str]] = []
    missing: list[int] = []

    def result(**values) -> FetchResult:
        return FetchResult(
            url=url,
            fetched_at=fetched_at,
            duration_ms=int((time.monotonic() - started) * 1000),
            request_headers=request_headers,
            **values,
        )

    def route(route) -> None:
        request = route.request
        if request.resource_type in BLOCKED_RESOURCES:
            route.abort()
        elif (urlsplit(request.url).hostname or "") not in hosts:
            route.abort()  # advertisements, trackers, maps
        elif may_request is not None and not may_request(request.url):
            route.abort()  # disallowed by robots.txt
        else:
            route.continue_()

    def on_response(response) -> None:
        if response.request.resource_type not in DATA_REQUESTS:
            return
        if response.status in rule.data_missing_statuses:
            missing.append(response.status)
        elif failed_data_status(response.status):
            headers = {name.lower(): value for name, value in response.headers.items()}
            failed.append((response.status, headers, response.url))

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(args=["--disable-dev-shm-usage"])
            try:
                context = browser.new_context(user_agent=user_agent, service_workers="block")
                page = context.new_page()
                page.route("**/*", route)
                page.on("response", on_response)

                response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                if response is None:
                    return result(error="no answer to the page load")
                headers = {name.lower(): value for name, value in response.headers.items()}
                if not 200 <= response.status < 300:
                    return result(status_code=response.status, headers=headers)

                deadline = time.monotonic() + rule.timeout_seconds
                state = "missing: " + rule.wait_for
                arguments = {
                    "wait_for": rule.wait_for,
                    "filled": rule.filled,
                    "not_found": rule.not_found,
                }
                while True:
                    state = page.evaluate(RENDER_STATE, arguments)
                    if state in ("content", "not_found") or failed or missing:
                        break
                    if time.monotonic() >= deadline:
                        break
                    page.wait_for_timeout(POLL_MILLISECONDS)

                if state == "content":
                    return result(
                        status_code=response.status,
                        headers=headers,
                        body=page.content().encode("utf-8"),
                    )
                if state == "not_found":
                    return result(
                        status_code=response.status,
                        headers=headers,
                        verdict="missing",
                        error="the page says that the listing does not exist",
                    )
                if missing:
                    return result(
                        status_code=response.status,
                        headers=headers,
                        verdict="missing",
                        error=f"the page's data request answered HTTP {missing[0]}: no listing",
                    )
                if failed:
                    status, data_headers, _ = failed[0]
                    if "retry-after" in data_headers:
                        headers["retry-after"] = data_headers["retry-after"]
                    return result(
                        status_code=response.status,
                        headers=headers,
                        verdict=classify(status),
                        error=f"a data request of the page answered HTTP {status}",
                    )
                return result(
                    status_code=response.status,
                    headers=headers,
                    verdict="retry",
                    error=f"not rendered after {rule.timeout_seconds:g} s ({state})",
                )
            finally:
                browser.close()
    except PlaywrightError as error:
        name = type(error).__name__
        kind = "timeout" if "Timeout" in name else "browser error"
        first_line = str(error).splitlines()[0][:200] if str(error) else name
        return result(error=f"{kind}: {first_line}")
