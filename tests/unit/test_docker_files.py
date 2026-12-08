"""Checks on the Docker files that a build alone would only catch late."""

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_the_chromium_stage_uses_the_playwright_version_of_uv_lock():
    """The Chromium build Playwright installs depends on its version: the
    stage that installs Chromium and the worker's playwright must agree."""
    dockerfile = (ROOT / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")
    pinned = re.search(r"ARG PLAYWRIGHT_VERSION=(\S+)", dockerfile).group(1)
    lock = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
    locked = next(p["version"] for p in lock["package"] if p["name"] == "playwright")
    assert pinned == locked


def test_the_pgvector_download_is_checked_against_a_fixed_hash():
    dockerfile = (ROOT / "docker" / "postgres.Dockerfile").read_text(encoding="utf-8")
    assert re.search(r"ARG PGVECTOR_SHA256=[0-9a-f]{64}\n", dockerfile)
    assert "sha256sum -c -" in dockerfile
