"""The Phase 2 pipeline on the running system (P13, decision D-089).

The editable catalogue of the test site is crawled; the crawler writes
an `index` job with every new document version (the outbox); the
scheduler publishes it; `worker-pipeline` cuts the version into chunks
and adds the `embed` jobs; `worker-embed` embeds the chunks through the
cache. The system must run with `INDEX_TEST_SITES=true` and, in CI, the
fake embedding model.
"""

import threading
import time
import uuid

import httpx
import pytest
from sqlalchemy import func, select, text, update

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.jobs.lifecycle import Backoff
from crawler.models.cache import text_hash
from crawler.models.providers.fake import FakeEmbeddingModel
from crawler.pipeline import admin, embed, index
from crawler.pipeline import run as pipeline_run
from crawler.pipeline.chunker import SETTINGS
from crawler.pipeline.outbox import EMBED, INDEX

SITE = "testsite_edit"
HOST = "edit.testsite"
TESTSITE = "http://testsite:8000"

pytestmark = pytest.mark.skipif(
    not get_settings().index_test_sites,
    reason="the system runs without INDEX_TEST_SITES=true: test sites are not indexed",
)


@pytest.fixture
def catalogue(system):
    system.forget(SITE)
    return system


def edit(action: str, **params) -> None:
    httpx.post(f"{TESTSITE}/__{action}", params=params, timeout=10).raise_for_status()


def document(item: int) -> m.Document:
    with session_scope() as session:
        return session.scalars(
            select(m.Document).where(m.Document.url.like(f"%/edit/item/{item}"))
        ).one()


def site_jobs(state_filter=None) -> list[m.PipelineJob]:
    with session_scope() as session:
        query = (
            select(m.PipelineJob)
            .join(m.Document, m.Document.id == m.PipelineJob.document_id)
            .where(m.Document.site_key == SITE)
            .order_by(m.PipelineJob.id)
        )
        if state_filter is not None:
            query = query.where(m.PipelineJob.state.in_(state_filter))
        return list(session.scalars(query))


def wait_for_pipeline(timeout: float = 120) -> list[m.PipelineJob]:
    """Until every pipeline job of the catalogue has ended."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        jobs = site_jobs()
        if jobs and not [job for job in jobs if job.state in m.ACTIVE_STATES]:
            return jobs
        time.sleep(0.5)
    raise AssertionError(f"pipeline jobs still running after {timeout} s: {site_jobs()}")


def active_chunks() -> dict[int, dict[str, set[tuple[int, str]]]]:
    """document id -> setting -> {(chunk id, content hash)} of the active chunks."""
    found: dict[int, dict[str, set[tuple[int, str]]]] = {}
    with session_scope() as session:
        rows = session.execute(
            select(m.Chunk.document_id, m.Chunk.setting, m.Chunk.id, m.Chunk.content_hash).where(
                m.Chunk.site_key == SITE, m.Chunk.active.is_(True)
            )
        )
        for document_id, setting, chunk_id, content_hash in rows:
            found.setdefault(document_id, {}).setdefault(setting, set()).add(
                (chunk_id, content_hash)
            )
    return found


def calls_since(call_id: int) -> tuple[int, int]:
    """(embedding calls, embedded items) written to `model_calls` after `call_id`.

    Only the embedding role: a changed page is also read again for the
    graph (an `extract` call), which is not what these tests count.
    """
    with session_scope() as session:
        calls, items = session.execute(
            select(func.count(), func.coalesce(func.sum(m.ModelCall.items), 0)).where(
                m.ModelCall.id > call_id, m.ModelCall.role == "embed"
            )
        ).one()
    return calls, items


def last_call_id() -> int:
    with session_scope() as session:
        return session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0)))


def cached(hashes: set[str]) -> set[str]:
    with session_scope() as session:
        return set(
            session.execute(
                text("SELECT content_hash FROM embeddings WHERE content_hash = ANY(:hashes)"),
                {"hashes": sorted(hashes)},
            ).scalars()
        )


def test_every_new_version_is_indexed_and_embedded(catalogue):
    summary = catalogue.crawl(SITE)
    jobs = wait_for_pipeline()

    with session_scope() as session:
        versions = session.scalars(
            select(m.DocumentVersion.id)
            .join(m.Document, m.Document.id == m.DocumentVersion.document_id)
            .where(m.Document.site_key == SITE)
        ).all()
    index_jobs = [job for job in jobs if job.kind == INDEX]
    embed_jobs = [job for job in jobs if job.kind == EMBED]
    # The outbox: exactly one index job per stored version.
    # Four listings and the list page, which is "stored" on every crawl.
    assert summary["by_outcome"].get("stored") == len(versions) + 1 == 5
    assert sorted(job.version_id for job in index_jobs) == sorted(versions)
    # One embed job per version and setting.
    assert len(embed_jobs) == len(versions) * len(SETTINGS)
    assert {job.state for job in jobs} == {m.DONE}

    chunks = active_chunks()
    assert len(chunks) == 4
    for per_setting in chunks.values():
        assert set(per_setting) == set(SETTINGS)
        hashes = {content_hash for pairs in per_setting.values() for _, content_hash in pairs}
        assert cached(hashes) == hashes, "an active chunk has no vector"
    # The site's boilerplate rule (nothing else of the page) is not in any chunk.
    with session_scope() as session:
        texts = session.scalars(select(m.Chunk.text).where(m.Chunk.site_key == SITE)).all()
    assert not any("Advertisement" in chunk_text for chunk_text in texts)


def test_an_edited_page_changes_only_its_own_chunks(catalogue):
    catalogue.crawl(SITE)
    wait_for_pipeline()
    before = active_chunks()
    edited = document(1).id
    first_call = last_call_id()

    # A rent that no earlier run used, so its text is not in the cache.
    edit("edit", item=1, rent=1000 + uuid.uuid4().int % 9000)
    summary = catalogue.crawl(SITE)
    assert summary["by_outcome"] == {"stored": 2, "unchanged": 3}  # the list page and item 1
    wait_for_pipeline()
    after = active_chunks()

    # The other pages: the very same chunk rows, untouched.
    for document_id, per_setting in before.items():
        if document_id != edited:
            assert after[document_id] == per_setting
    # The edited page: new chunks for its new version; the old ones retired.
    old = {pair for pairs in before[edited].values() for pair in pairs}
    new = {pair for pairs in after[edited].values() for pair in pairs}
    assert not old & new
    with session_scope() as session:
        retired = session.execute(
            select(m.Chunk.active, m.Chunk.retired_at, m.Chunk.version_id).where(
                m.Chunk.id.in_([chunk_id for chunk_id, _ in old])
            )
        ).all()
        current = session.scalar(
            select(m.DocumentVersion.id).where(
                m.DocumentVersion.document_id == edited, m.DocumentVersion.version == 2
            )
        )
        new_versions = set(
            session.scalars(select(m.Chunk.version_id).where(m.Chunk.id.in_([i for i, _ in new])))
        )
    assert all(not active and retired_at is not None for active, retired_at, _ in retired)
    assert new_versions == {current}

    # Only the texts that changed were sent to the model.
    changed = {h for _, h in new} - {h for _, h in old}
    calls, items = calls_since(first_call)
    assert changed and items == len(changed)
    assert calls >= 1


def test_an_unchanged_recrawl_costs_no_job_and_no_model_call(catalogue):
    catalogue.crawl(SITE)
    jobs_before = len(wait_for_pipeline())
    first_call = last_call_id()

    summary = catalogue.crawl(SITE)
    assert summary["by_outcome"] == {"stored": 1, "unchanged": 4}  # "stored": the list page
    time.sleep(3)  # time for anything that would have been queued
    assert len(site_jobs()) == jobs_before
    assert calls_since(first_call) == (0, 0)


def test_a_reindex_with_the_same_chunker_is_all_cache_hits(catalogue):
    catalogue.crawl(SITE)
    wait_for_pipeline()
    before = active_chunks()
    first_call = last_call_id()
    with session_scope() as session:
        generation = session.scalar(select(func.max(m.PipelineJob.generation))) + 1

    added = admin.enqueue_current(generation=generation, site_key=SITE)
    assert added["jobs_added"] == 4
    jobs = [job for job in wait_for_pipeline() if job.generation == generation]

    assert len(jobs) == 4 + 4 * len(SETTINGS)
    assert calls_since(first_call) == (0, 0)
    embeds = [job for job in jobs if job.kind == EMBED]
    assert all(job.detail.startswith("embedded 0,") for job in embeds), embeds[0].detail
    assert active_chunks() == before


def test_a_failing_pipeline_job_is_retried_then_dead_lettered_then_retried(catalogue, monkeypatch):
    """The same lifecycle as a crawl task: attempts, backoff, dead letter, retry."""
    catalogue.crawl(SITE)
    wait_for_pipeline()
    target = document(3)
    with session_scope() as session:
        version_id = session.scalar(
            select(m.DocumentVersion.id).where(m.DocumentVersion.document_id == target.id)
        )
        generation = session.scalar(select(func.max(m.PipelineJob.generation))) + 1
        job = m.PipelineJob(
            kind=INDEX,
            document_id=target.id,
            version_id=version_id,
            generation=generation,
            state=m.QUEUED,  # not published: this test runs it itself
        )
        session.add(job)
        session.flush()
        job_id = job.id

    def broken(*_args, **_kwargs):
        raise RuntimeError("chunker exploded")

    monkeypatch.setattr(index, "index_version", broken)
    # Two attempts, and a long wait between them, so that the scheduler
    # does not hand the job to a real worker in the middle of the test.
    monkeypatch.setattr(pipeline_run, "backoff", lambda _settings: Backoff(2, 3600, 3600))

    assert pipeline_run.run(job_id, "scenario@test") == "retry"
    with session_scope() as session:
        job = session.get(m.PipelineJob, job_id)
        assert (job.state, job.attempts) == (m.RETRY_WAIT, 1)
        assert "chunker exploded" in job.last_error
        session.execute(
            update(m.PipelineJob).where(m.PipelineJob.id == job_id).values(state=m.QUEUED)
        )
    assert pipeline_run.run(job_id, "scenario@test") == "dead"

    letters = [letter for letter in admin.list_dead_letters("open") if letter["job_id"] == job_id]
    assert len(letters) == 1
    assert letters[0]["attempts"] == 2 and letters[0]["kind"] == INDEX

    # Retried from the list: back to pending, and a real worker finishes it.
    monkeypatch.undo()
    assert admin.retry_dead_letter(letters[0]["id"], by="scenario") == job_id
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        with session_scope() as session:
            job = session.get(m.PipelineJob, job_id)
        if job.state == m.DONE:
            break
        time.sleep(0.5)
    assert (job.state, job.outcome) == (m.DONE, "indexed")
    assert job.locked_by != "scenario@test"
    statuses = [
        letter["status"] for letter in admin.list_dead_letters() if letter["job_id"] == job_id
    ]
    assert statuses == ["retried"]


def test_the_pipeline_calls_no_website(catalogue):
    """Indexing reads stored versions only: no request beyond the crawl's own."""
    catalogue.crawl(SITE)
    requests_after_crawl = len(catalogue.log(HOST).entries)
    wait_for_pipeline()
    assert len(catalogue.log(HOST).entries) == requests_after_crawl


def test_two_jobs_that_share_a_text_send_it_to_the_model_once(system):
    """The advisory locks of the embed batches (the race found on lr-dev)."""
    sent: list[str] = []

    class SlowModel(FakeEmbeddingModel):
        def embed(self, texts):
            sent.extend(texts)
            time.sleep(1.0)  # both batches are in flight at the same time
            return super().embed(texts)

    model = SlowModel(get_settings().embedding_dimensions)
    seed = uuid.uuid4().hex
    texts = [f"A shared chunk text {seed}, number {number}." for number in range(3)]
    batch = [(text_hash(chunk_text), chunk_text) for chunk_text in texts]
    first_call = last_call_id()

    def one_job(part):
        with session_scope() as session:
            embed.embed_batch(session, model, part, dimensions=model.dimensions, job_id=None)

    jobs = [
        threading.Thread(target=one_job, args=(batch,)),
        threading.Thread(target=one_job, args=(list(reversed(batch[1:])),)),
    ]
    for job in jobs:
        job.start()
    for job in jobs:
        job.join(timeout=30)

    assert sorted(sent) == sorted(texts), "a text was sent to the model twice"
    hashes = {content_hash for content_hash, _ in batch}
    assert cached(hashes) == hashes
    assert calls_since(first_call)[1] == len(texts)  # each text counted once
