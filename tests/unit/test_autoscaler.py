"""The decision function and the lease of the autoscaler, without Docker or Redis."""

from crawler.autoscaler.decide import Memory, SiteLoad, desired_workers, next_step
from crawler.autoscaler.lock import KEY, Lease

BOUNDS = {"minimum": 1, "maximum": 4, "rate_per_worker": 1.0, "target_seconds": 60}


def site(backlog, pages_per_second=100.0, seconds_per_page=0.5, name="bench"):
    return SiteLoad(name, backlog, pages_per_second, seconds_per_page)


# --- desired workers ----------------------------------------------------------------


def test_no_backlog_means_the_minimum():
    want = desired_workers([site(0)], current=3, **BOUNDS)
    assert want.desired == 1
    assert "no backlog" in want.reason


def test_the_backlog_and_the_measured_rate_set_the_count():
    # 150 pages at 1 page/s per worker, to be drained in 60 s: 3 workers.
    want = desired_workers([site(150)], current=1, **BOUNDS)
    assert want.desired == 3
    assert want.details["for_backlog"] == 3
    # A faster measured rate needs fewer workers for the same backlog.
    faster = desired_workers([site(150)], current=1, **{**BOUNDS, "rate_per_worker": 2.5})
    assert faster.desired == 1


def test_the_maximum_and_the_minimum_hold():
    want = desired_workers([site(10_000)], current=1, **BOUNDS)
    assert want.desired == 4
    assert "maximum" in want.reason
    low = desired_workers([site(1)], current=1, **{**BOUNDS, "minimum": 2})
    assert low.desired == 2


def test_a_low_rate_limit_caps_the_count_and_says_so():
    # One page every 3 s (after the margin: 0.28/s), 8 s a page: 3 workers useful.
    slow = site(500, pages_per_second=0.33 * 0.85, seconds_per_page=8.0, name="isold")
    want = desired_workers([slow], current=1, **BOUNDS)
    assert slow.useful_workers == 3
    assert want.desired == 3
    assert want.capped_by_rate_limit
    assert "rate limits make only 3 useful" in want.reason


def test_the_cap_adds_up_over_the_sites_with_a_backlog():
    a = site(500, pages_per_second=0.28, seconds_per_page=8.0, name="isold")  # 3
    b = site(500, pages_per_second=0.28, seconds_per_page=4.0, name="pbm")  # 2
    idle = site(0, pages_per_second=100, seconds_per_page=1.0, name="idle")  # 0
    want = desired_workers([a, b, idle], current=1, **{**BOUNDS, "maximum": 10})
    assert want.details["rate_limit_cap"] == 5
    assert want.desired == 5


def test_a_site_with_a_backlog_is_always_worth_one_worker():
    tiny = site(5, pages_per_second=0.01, seconds_per_page=0.1)
    assert tiny.useful_workers == 1


# --- acting: up fast, down slowly ------------------------------------------------------


def step(want, current, now, memory):
    return next_step(
        want,
        current=current,
        now=now,
        memory=memory,
        up_cooldown=30,
        down_cooldown=120,
        down_after_checks=3,
    )


def test_scale_up_goes_to_the_desired_count_at_once():
    memory = Memory()
    result = step(desired_workers([site(10_000)], current=1, **BOUNDS), 1, 0.0, memory)
    assert (result.action, result.target) == ("up", 4)


def test_scale_up_waits_for_its_cool_down():
    memory = Memory(last_change_at=100.0)
    want = desired_workers([site(10_000)], current=2, **BOUNDS)
    assert step(want, 2, 110.0, memory).action == "hold"
    assert step(want, 2, 131.0, memory).action == "up"


def test_scale_down_needs_several_checks_and_a_longer_cool_down():
    memory = Memory(last_change_at=0.0)
    idle = desired_workers([site(0)], current=4, **BOUNDS)
    # Three checks in a row must agree ...
    assert step(idle, 4, 200.0, memory).action == "hold"
    assert step(idle, 4, 210.0, memory).action == "hold"
    result = step(idle, 4, 220.0, memory)
    # ... and then it goes down by one worker only.
    assert (result.action, result.target) == ("down", 3)
    # The next step down waits for the down cool-down again.
    for now in (230.0, 240.0, 250.0, 300.0):
        assert step(idle, 3, now, memory).action == "hold"
    assert step(idle, 3, 341.0, memory).action == "down"


def test_a_burst_of_work_resets_the_down_streak():
    memory = Memory(last_change_at=0.0)
    idle = desired_workers([site(0)], current=4, **BOUNDS)
    busy = desired_workers([site(240)], current=4, **BOUNDS)
    step(idle, 4, 200.0, memory)
    step(idle, 4, 210.0, memory)
    step(busy, 4, 220.0, memory)  # back to 4 wanted: the streak starts again
    assert step(idle, 4, 230.0, memory).action == "hold"
    assert memory.lower_streak == 1


# --- the lease -------------------------------------------------------------------------


class FakeRedis:
    """Enough of Redis for the lease: SET NX PX, GET and the two scripts."""

    def __init__(self):
        self.data = {}

    def set(self, key, value, nx=False, px=None):
        if nx and key in self.data:
            return None
        self.data[key] = value
        return True

    def get(self, key):
        return self.data.get(key)

    def expire(self, key):
        self.data.pop(key, None)

    def register_script(self, source):
        def run(keys, args):
            if self.data.get(keys[0]) != args[0]:
                return 0
            if "DEL" in source:
                del self.data[keys[0]]
            return 1

        return run


def test_only_one_autoscaler_holds_the_lease():
    client = FakeRedis()
    first, second = Lease(client, 15, "first"), Lease(client, 15, "second")

    assert first.hold() is True
    assert second.hold() is False
    assert first.hold() is True  # renewal
    assert client.get(KEY) == "first"


def test_a_lease_that_expired_goes_to_the_other_copy():
    client = FakeRedis()
    first, second = Lease(client, 15, "first"), Lease(client, 15, "second")
    first.hold()
    client.expire(KEY)  # the first copy died; its lease ran out

    assert second.hold() is True
    # The first copy, back, cannot renew or release the other's lease.
    assert first.hold() is False
    first.release()
    assert client.get(KEY) == "second"
