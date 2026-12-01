"""Duplicate messages, lost locks and crash loops, at the level of one task.

These run the worker's own functions against the real database. What
happens when a container is really killed is shown by
scripts/scenario-kill-worker.sh.
"""

import pytest

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.core.urls import url_hash
from crawler.worker import job


@pytest.fixture
def queued_task() -> int:
    """A task in state `queued`, in a crawl that the scheduler leaves alone."""
    url = f"http://claims.scenario:8000/item/{id(object())}"
    with session_scope() as session:
        crawl = m.Crawl(site_key="testsite_slow", status="completed", max_pages=10)
        session.add(crawl)
        session.flush()
        task = m.CrawlTask(
            crawl_id=crawl.id,
            site_key="testsite_slow",
            url=url,
            url_hash=url_hash(url),
            kind="listing",
            state=m.QUEUED,
        )
        session.add(task)
        session.flush()
        return task.id


def task_row(task_id: int) -> m.CrawlTask:
    with session_scope() as session:
        return session.get(m.CrawlTask, task_id)


def test_only_one_of_two_messages_for_the_same_task_gets_it(queued_task):
    first = job._claim(queued_task, "worker@one")
    second = job._claim(queued_task, "worker@two")

    assert first is not None
    assert second is None
    assert task_row(queued_task).locked_by == "worker@one"


def test_a_message_for_a_task_that_waits_for_a_retry_is_dropped(queued_task):
    with session_scope() as session:
        session.get(m.CrawlTask, queued_task).state = m.RETRY_WAIT

    # The backoff is respected: a duplicate message cannot start it early.
    assert job.run(queued_task, "worker@one") == "dropped"
    assert task_row(queued_task).state == m.RETRY_WAIT


@pytest.mark.parametrize("state", [m.DONE, m.DEAD, m.SKIPPED, m.CANCELLED, m.PENDING])
def test_a_message_for_a_task_in_any_other_state_is_dropped(queued_task, state):
    with session_scope() as session:
        session.get(m.CrawlTask, queued_task).state = state

    assert job.run(queued_task, "worker@one") == "dropped"
    assert task_row(queued_task).state == state


def test_a_message_for_a_task_that_does_not_exist_is_dropped():
    assert job.run(2_000_000_000, "worker@one") == "dropped"


def test_a_worker_that_lost_its_lock_cannot_write(queued_task):
    slow_worker = job._claim(queued_task, "worker@slow")

    # The sweeper decides the worker is gone and gives the task back...
    with session_scope() as session:
        task = session.get(m.CrawlTask, queued_task)
        task.state = m.QUEUED
        task.lock_token = None
    # ...and another worker takes it.
    other_worker = job._claim(queued_task, "worker@other")
    assert other_worker is not None

    # The first worker wakes up and tries to store its result.
    with pytest.raises(job.LostLock), session_scope() as session:
        job._locked_task(session, slow_worker)

    # The second worker's lock is intact.
    with session_scope() as session:
        assert job._locked_task(session, other_worker).locked_by == "worker@other"


def test_a_task_that_keeps_stopping_workers_goes_to_the_dead_letter_list(queued_task):
    settings = get_settings()
    # Workers claimed it and never came back, as often as is allowed.
    with session_scope() as session:
        session.get(
            m.CrawlTask, queued_task
        ).unfinished_deliveries = settings.max_unfinished_deliveries

    assert job.run(queued_task, "worker@next") == "dead"

    task = task_row(queued_task)
    assert task.state == m.DEAD
    assert "workers stopped" in task.last_error
    with session_scope() as session:
        letters = session.query(m.DeadLetter).filter_by(task_id=queued_task).all()
        assert [(letter.death_no, letter.status) for letter in letters] == [(1, "open")]


def test_waiting_for_a_paused_host_does_not_count_as_a_crash(queued_task):
    # Claim, defer, give back to the queue: many times more than the limit.
    for _ in range(get_settings().max_unfinished_deliveries + 3):
        claimed = job._claim(queued_task, "worker@one")
        assert claimed is not None
        assert job._defer(claimed, 0.1, "host is paused") == "deferred"
        with session_scope() as session:
            session.get(m.CrawlTask, queued_task).state = m.QUEUED

    task = task_row(queued_task)
    assert task.unfinished_deliveries == 0
    assert task.attempts == 0
    assert task.state == m.QUEUED


def test_an_unexpected_error_becomes_a_counted_retry_not_a_stuck_task(queued_task, monkeypatch):
    def explode(*_args, **_kwargs):
        raise RuntimeError("something nobody foresaw")

    monkeypatch.setattr(job, "_process", explode)

    assert job.run(queued_task, "worker@one") == "retry"

    task = task_row(queued_task)
    assert task.state == m.RETRY_WAIT
    assert task.attempts == 1
    assert task.unfinished_deliveries == 0
    assert task.lock_token is None
    assert "unexpected error: RuntimeError" in task.last_error
