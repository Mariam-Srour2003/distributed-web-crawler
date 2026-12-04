"""How many workers of one kind are wanted, and whether to act now.

Pure functions: everything they need is passed in, so they are tested
without Docker, RabbitMQ or a database.

Desired workers (decision D-074):

1. **Backlog.** Messages waiting or in progress in the kind's queues.
2. **Measured rate.** Pages one worker finishes per second, measured
   over the last minutes; a default before anything was measured.
3. **Target drain time.** How fast the backlog should be gone:
   backlog / (rate per worker x target seconds) workers.
4. **Rate-limit cap.** A site's shared limit lets only so many workers
   be useful: limit x margin x seconds per page (a worker spends a
   page's time on each token). The cap is the sum over the sites that
   have a backlog. More workers than that would only wait for tokens.
5. **Bounds.** Between the kind's minimum and maximum.

Acting (stability): scale up at once, one step to the desired count,
after an up cool-down; scale down one worker at a time, only after the
desired count was lower for several checks in a row and after a longer
cool-down since the last change.
"""

import math
from dataclasses import dataclass, field


@dataclass(frozen=True)
class SiteLoad:
    """What one site's queue holds and what its rate limit allows."""

    site: str
    backlog: int
    pages_per_second: float  # the site's shared limit, after the margin
    seconds_per_page: float  # measured time a worker spends on one page

    @property
    def useful_workers(self) -> int:
        """Workers that can be busy at once without waiting for tokens."""
        if self.backlog <= 0:
            return 0
        return max(1, math.ceil(self.pages_per_second * self.seconds_per_page))


@dataclass(frozen=True)
class Want:
    desired: int
    reason: str
    capped_by_rate_limit: bool = False
    details: dict = field(default_factory=dict)


def desired_workers(
    sites: list[SiteLoad],
    *,
    current: int,
    minimum: int,
    maximum: int,
    rate_per_worker: float,
    target_seconds: float,
) -> Want:
    """The number of workers wanted for one kind, with the reason."""
    backlog = sum(site.backlog for site in sites)
    if backlog <= 0:
        return Want(minimum, f"no backlog: down to the minimum ({minimum})", details={"backlog": 0})

    for_backlog = math.ceil(backlog / (max(rate_per_worker, 1e-6) * target_seconds))
    cap = sum(site.useful_workers for site in sites)
    want = min(for_backlog, cap)
    capped = cap < for_backlog
    bounded = max(minimum, min(maximum, want))
    details = {
        "backlog": backlog,
        "rate_per_worker": round(rate_per_worker, 3),
        "target_seconds": target_seconds,
        "for_backlog": for_backlog,
        "rate_limit_cap": cap,
        "cap_by_site": {site.site: site.useful_workers for site in sites if site.backlog > 0},
    }
    if capped and bounded == want:
        reason = (
            f"backlog {backlog} needs {for_backlog}, but the rate limits make only {cap} useful"
        )
    elif bounded == maximum and want > maximum:
        reason = f"backlog {backlog} needs {want}; held at the maximum ({maximum})"
    elif bounded == minimum and want < minimum:
        reason = f"backlog {backlog} needs {want}; held at the minimum ({minimum})"
    else:
        reason = (
            f"backlog {backlog} at {rate_per_worker:.2f} pages/s per worker "
            f"drains in {target_seconds:.0f} s with {bounded}"
        )
    return Want(bounded, reason, capped_by_rate_limit=capped and bounded == want, details=details)


@dataclass
class Memory:
    """What the autoscaler remembers between checks, for one kind."""

    last_change_at: float = float("-inf")
    lower_streak: int = 0


@dataclass(frozen=True)
class Step:
    action: str  # "up", "down" or "hold"
    target: int
    reason: str


def next_step(
    want: Want,
    *,
    current: int,
    now: float,
    memory: Memory,
    up_cooldown: float,
    down_cooldown: float,
    down_after_checks: int,
) -> Step:
    """Whether to act now, towards the desired count. Updates `memory`."""
    if want.desired > current:
        memory.lower_streak = 0
        if now - memory.last_change_at < up_cooldown:
            wait = up_cooldown - (now - memory.last_change_at)
            return Step("hold", current, f"up wanted ({want.desired}), cool-down {wait:.0f} s left")
        memory.last_change_at = now
        return Step("up", want.desired, f"up to {want.desired}: {want.reason}")

    if want.desired < current:
        memory.lower_streak += 1
        if memory.lower_streak < down_after_checks:
            return Step(
                "hold",
                current,
                f"down wanted ({want.desired}), {memory.lower_streak} of "
                f"{down_after_checks} checks",
            )
        if now - memory.last_change_at < down_cooldown:
            wait = down_cooldown - (now - memory.last_change_at)
            return Step(
                "hold", current, f"down wanted ({want.desired}), cool-down {wait:.0f} s left"
            )
        memory.last_change_at = now
        memory.lower_streak = 0
        return Step("down", current - 1, f"down to {current - 1}: {want.reason}")

    memory.lower_streak = 0
    return Step("hold", current, f"at the desired count: {want.reason}")
