import threading

from fastapi.testclient import TestClient

from crawler.scheduler.main import run
from crawler.testsite.app import app as site_app


def test_the_scheduler_stops_when_asked():
    stop = threading.Event()
    stop.set()

    assert run(stop, tick_seconds=0.01) == 0


def test_the_scheduler_ticks_until_stopped():
    stop = threading.Event()
    timer = threading.Timer(0.05, stop.set)
    timer.start()

    ticks = run(stop, tick_seconds=0.01)

    timer.join()
    assert ticks >= 1


def test_the_test_site_serves_a_page_and_a_robots_file():
    client = TestClient(site_app)

    home = client.get("/")
    robots = client.get("/robots.txt")

    assert home.status_code == 200
    assert "<h1>Local test site</h1>" in home.text
    assert robots.status_code == 200
    assert "Disallow: /private/" in robots.text
