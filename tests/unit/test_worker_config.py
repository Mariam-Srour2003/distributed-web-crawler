"""The Celery settings the design depends on (architecture, section 4.4)."""

from crawler.worker.__main__ import worker_arguments
from crawler.worker.app import celery_app, ping


def test_a_job_is_acknowledged_only_after_it_has_finished():
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.task_reject_on_worker_lost is True


def test_a_worker_holds_one_message_at_a_time():
    assert celery_app.conf.worker_prefetch_multiplier == 1


def test_no_result_backend_is_used():
    assert celery_app.conf.task_ignore_result is True
    assert celery_app.conf.result_backend is None


def test_publishing_waits_for_the_broker_to_confirm():
    assert celery_app.conf.broker_transport_options == {"confirm_publish": True}


def test_there_is_one_durable_queue_per_site():
    queues = {queue.name: queue for queue in celery_app.conf.task_queues}

    assert {"site.confidence", "site.isold", "site.pbm"} <= set(queues)
    assert "site.testsite_bench" in queues
    assert all(queue.durable for queue in queues.values())


def test_the_ping_job_runs():
    assert ping.run() == "pong"


def test_each_worker_container_runs_one_process_and_names_itself():
    arguments = worker_arguments("abc123", ["site.a", "site.b"])

    assert "--concurrency=1" in arguments
    assert "--prefetch-multiplier=1" in arguments
    assert "--queues=site.a,site.b" in arguments
    assert "--hostname=worker@abc123" in arguments
