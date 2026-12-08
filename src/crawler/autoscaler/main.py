"""The autoscaler's loop: measure, decide, act, record. One copy acts.

Every few seconds, for each kind of worker (`worker` for the static
sites, `worker-browser` for the JavaScript site, `worker-pipeline` and
`worker-embed` for the Phase 2 pipeline):

1. take or renew the lease in Redis; without it, do nothing;
2. read the current state from Docker (running and dead containers):
   nothing about the workers is kept in memory that Docker cannot
   tell again, so a restarted autoscaler simply continues;
3. replace workers that died (a container of the service that exited
   without the autoscaler stopping it);
4. measure backlog, rate per worker, seconds per page and rate limits;
5. decide the desired count and whether to act now;
6. act: add copies of a running worker, or stop one worker that has no
   task in progress;
7. record the state and the decision in Redis, for `/health`.

The switch: `AUTOSCALE_ENABLED` in the environment, overridden by the
Redis key `autoscaler:enabled` ("1" or "0") when it is set, so that it
can be turned off and on without restarting anything.
"""

import json
import logging
import time
from dataclasses import asdict

import redis

from crawler.autoscaler import measure
from crawler.autoscaler.decide import Memory, desired_workers, next_step
from crawler.autoscaler.docker_api import Container, Docker
from crawler.autoscaler.lock import Lease
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites

logger = logging.getLogger("crawler.autoscaler")

KINDS = {
    "worker": "http",
    "worker-browser": "browser",
    "worker-pipeline": "pipeline.index",
    "worker-embed": "pipeline.embed",
    "worker-answer": "pipeline.answer",
}
# The pools that take pipeline jobs, with the queue each one reads.
PIPELINE_POOLS = {"worker-pipeline", "worker-embed", "worker-answer"}
STATE_KEY = "autoscaler:state:{}"
MEMORY_KEY = "autoscaler:memory:{}"
ENABLED_KEY = "autoscaler:enabled"
STOPPING_KEY = "autoscaler:stopping"


def bounds(settings: Settings, service: str) -> tuple[int, int]:
    if service == "worker":
        return settings.autoscale_worker_min, settings.autoscale_worker_max
    if service == "worker-pipeline":
        return settings.autoscale_pipeline_min, settings.autoscale_pipeline_max
    if service == "worker-embed":
        return settings.autoscale_embed_min, settings.autoscale_embed_max
    if service == "worker-answer":
        return settings.autoscale_answer_min, settings.autoscale_answer_max
    return settings.autoscale_browser_min, settings.autoscale_browser_max


def job_table(service: str) -> str:
    return "pipeline_jobs" if service in PIPELINE_POOLS else "crawl_tasks"


def enabled(client: redis.Redis, settings: Settings) -> bool:
    override = client.get(ENABLED_KEY)
    if override is not None:
        return (override.decode() if isinstance(override, bytes) else override) == "1"
    return settings.autoscale_enabled


def load_memory(client: redis.Redis, service: str) -> Memory:
    raw = client.get(MEMORY_KEY.format(service))
    if raw:
        return Memory(**json.loads(raw))
    # First start: count the start as a change, so that nothing is
    # scaled down before a full cool-down has passed.
    return Memory(last_change_at=time.time())


def save_memory(client: redis.Redis, service: str, memory: Memory) -> None:
    client.set(MEMORY_KEY.format(service), json.dumps(asdict(memory)))


def record(client: redis.Redis, service: str, **state) -> None:
    state["at"] = time.time()
    client.set(STATE_KEY.format(service), json.dumps(state), ex=3600)
    logger.info("%s: %s", service, state.get("decision"))


def one_kind(
    service: str,
    *,
    docker: Docker,
    project: str,
    client: redis.Redis,
    settings: Settings,
) -> None:
    sites = load_sites(settings.sites_file)
    containers = docker.containers(project, service)
    running = [c for c in containers if c.state == "running"]
    stopping = {s.decode() if isinstance(s, bytes) else s for s in client.smembers(STOPPING_KEY)}
    dead = [c for c in containers if c.state in ("exited", "dead") and c.id not in stopping]
    minimum, maximum = bounds(settings, service)

    # A worker that died is removed; the count below then drops and the
    # missing worker is added back at once, without waiting for a cool-down.
    for container in dead:
        logger.warning("%s: %s exited without being stopped; replacing it", service, container.name)
        docker.remove(container)
    replace = bool(dead)

    table = job_table(service)
    if service in PIPELINE_POOLS:
        loads = measure.pipeline_loads(settings, KINDS[service])
    else:
        loads = measure.site_loads(settings, sites, KINDS[service])
    measured = measure.rate_per_worker(settings, [c.worker_name for c in running], table)
    busy_loads = [load for load in loads if load.backlog > 0]
    fallback = (
        sum(1 / max(load.seconds_per_page, 0.05) for load in busy_loads) / len(busy_loads)
        if busy_loads
        else 1.0
    )
    rate = measured or fallback
    want = desired_workers(
        loads,
        current=len(running),
        minimum=minimum,
        maximum=maximum,
        rate_per_worker=rate,
        target_seconds=settings.autoscale_target_seconds,
    )
    memory = load_memory(client, service)
    now = time.time()
    if replace and len(running) < max(want.desired, minimum):
        memory.last_change_at = float("-inf")  # replacing is not a scaling step
    step = next_step(
        want,
        current=len(running),
        now=now,
        memory=memory,
        up_cooldown=settings.autoscale_up_cooldown_seconds,
        down_cooldown=settings.autoscale_down_cooldown_seconds,
        down_after_checks=settings.autoscale_down_after_checks,
    )

    decision = step.reason
    if step.action == "up" and running:
        numbers = {c.number for c in containers}
        for _ in range(step.target - len(running)):
            number = max(numbers, default=0) + 1
            numbers.add(number)
            docker.add_like(running[0], project, service, number)
    elif step.action == "down":
        idle = [
            c
            for c in reversed(running)
            if c.worker_name not in measure.busy_workers([w.worker_name for w in running], table)
        ]
        if idle:
            victim: Container = idle[0]
            client.sadd(STOPPING_KEY, victim.id)
            try:
                docker.stop_and_remove(victim, settings.autoscale_stop_grace_seconds)
            finally:
                client.srem(STOPPING_KEY, victim.id)
            decision += f" (stopped {victim.name}, which had no task in progress)"
        else:
            memory.last_change_at = float("-inf")
            decision = f"down wanted ({step.target}), but every worker has a task in progress"
    elif step.action == "up":
        decision = "up wanted, but no running worker to copy; waiting for docker compose"
    if want.capped_by_rate_limit:
        logger.info("%s: the rate-limit cap stops scaling: %s", service, want.reason)
    save_memory(client, service, memory)
    record(
        client,
        service,
        enabled=True,
        current=len(running),
        desired=want.desired,
        action=step.action,
        decision=decision,
        capped_by_rate_limit=want.capped_by_rate_limit,
        replaced=[c.name for c in dead],
        details=want.details,
    )


def run_forever() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = get_settings()
    client = redis.Redis.from_url(settings.redis_url)
    lease = Lease(client, settings.autoscale_lease_seconds)
    docker = Docker()
    project = docker.own_project()
    logger.info("autoscaler for project %s, lease token %s", project, lease.token)
    while True:
        started = time.monotonic()
        try:
            if not lease.hold():
                logger.info("another autoscaler holds the lease; waiting")
            elif not enabled(client, settings):
                for service in KINDS:
                    running = [
                        c for c in docker.containers(project, service) if c.state == "running"
                    ]
                    record(
                        client,
                        service,
                        enabled=False,
                        current=len(running),
                        desired=len(running),
                        action="off",
                        decision="autoscaling is off",
                    )
            else:
                for service in KINDS:
                    one_kind(
                        service, docker=docker, project=project, client=client, settings=settings
                    )
        except Exception:
            logger.exception("autoscaler check failed; trying again")
        time.sleep(max(1.0, settings.autoscale_interval_seconds - (time.monotonic() - started)))
