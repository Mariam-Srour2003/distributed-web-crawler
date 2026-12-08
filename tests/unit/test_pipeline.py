"""Unit tests of the P13 pipeline: chunker, cache keys, re-index logic, roles."""

import hashlib

import pytest

from crawler.autoscaler.main import KINDS, PIPELINE_POOLS, bounds, job_table
from crawler.core.settings import Settings
from crawler.core.sites import IndexConfig, Site, load_sites
from crawler.models.cache import cache_key, text_hash
from crawler.models.registry import embedding_model
from crawler.pipeline.chunker import SETTINGS, ChunkSetting, chunk_version, split_long
from crawler.pipeline.embed import ROLE, batches, missing, vector_literal
from crawler.pipeline.index import same_chunks
from crawler.pipeline.outbox import is_indexed
from crawler.scheduler.engine import pipeline_queue
from crawler.worker.__main__ import queues_for

TITLE = "Apartment for rent in Achrafieh"

BLOCKS = [
    {"type": "heading", "level": 1, "text": TITLE},
    {"type": "paragraph", "text": "A bright flat on the fourth floor, close to Sassine."},
    {"type": "heading", "level": 2, "text": "Details"},
    {
        "type": "table",
        "rows": [["Bedrooms", "3"], ["Bathrooms", "2"], ["Area", "180 m2"]],
    },
    {"type": "heading", "level": 2, "text": "Features"},
    {"type": "heading", "level": 3, "text": "Inside"},
    {"type": "list", "items": ["Parquet floors", "Central heating"]},
    {"type": "paragraph", "text": "For more info, kindly contact us on the number above."},
]
BOILERPLATE = ["^For more info, kindly contact us"]


def test_every_chunk_starts_with_the_title_and_hashes_its_text() -> None:
    for setting in SETTINGS.values():
        for piece in chunk_version(TITLE, BLOCKS, setting, BOILERPLATE):
            assert piece.text.startswith(TITLE + "\n")
            assert piece.content_hash == hashlib.sha256(piece.text.encode()).hexdigest()


def test_boilerplate_is_left_out() -> None:
    pieces = chunk_version(TITLE, BLOCKS, SETTINGS["large"], BOILERPLATE)
    assert not any("kindly contact" in piece.text for piece in pieces)
    kept = chunk_version(TITLE, BLOCKS, SETTINGS["large"], [])
    assert any("kindly contact" in piece.text for piece in kept)


def test_arabic_breadcrumb_rule_matches_the_pbm_paragraph() -> None:
    sites = load_sites("config/sites.yaml")
    rules = sites.sites["pbm"].index.boilerplate
    blocks = [
        {"type": "paragraph", "text": "تأجير > شقق > بيروت"},
        {"type": "paragraph", "text": "شقة مفروشة في الحمرا مع شرفة كبيرة."},
    ]
    pieces = chunk_version("شقة للإيجار", blocks, SETTINGS["large"], rules)
    assert len(pieces) == 1
    assert "تأجير >" not in pieces[0].text
    assert "الحمرا" in pieces[0].text


def test_heading_path_is_worked_out_from_the_levels() -> None:
    small = ChunkSetting("tiny", 60)
    pieces = chunk_version(TITLE, BLOCKS, small, BOILERPLATE)
    paths = [piece.heading_path for piece in pieces]
    # The level-1 heading is the title itself: it is not repeated in the path.
    assert paths[0] == ""
    assert "Details" in paths
    assert "Features > Inside" in paths


def test_a_table_is_never_cut() -> None:
    rows = [[f"Row {i}", "x" * 30] for i in range(8)]
    blocks = [{"type": "table", "rows": rows}]
    pieces = chunk_version(TITLE, blocks, ChunkSetting("tiny", 50), [])
    assert len(pieces) == 1
    assert all(f"Row {i}: " in pieces[0].text for i in range(8))


def test_a_long_paragraph_is_cut_at_sentence_ends() -> None:
    sentence = "This sentence is about twenty-nine chars."
    text = " ".join([sentence] * 20)
    parts = split_long(text, 100)
    assert all(len(part) <= 100 for part in parts)
    assert all(part.endswith(".") for part in parts)
    assert " ".join(parts) == text


def test_a_word_longer_than_the_size_is_cut_at_the_size() -> None:
    assert split_long("x" * 250, 100) == ["x" * 100, "x" * 100, "x" * 50]


def test_small_sections_stay_together_and_keep_their_headings() -> None:
    pieces = chunk_version(TITLE, BLOCKS, SETTINGS["large"], BOILERPLATE)
    assert len(pieces) == 1
    assert "Features" in pieces[0].text and "Inside" in pieces[0].text


def test_the_two_settings_differ_only_in_size() -> None:
    long_blocks = [
        {"type": "heading", "level": 2, "text": "Description"},
        {"type": "paragraph", "text": " ".join(["A quiet street near the sea."] * 60)},
    ]
    large = chunk_version(TITLE, long_blocks, SETTINGS["large"], [])
    small = chunk_version(TITLE, long_blocks, SETTINGS["small"], [])
    assert len(small) > len(large) >= 2
    # Body at most 400 characters, plus the title and the heading path.
    assert all(len(piece.text) <= 400 + len(TITLE) + len("Description") + 3 for piece in small)


def test_chunking_is_deterministic() -> None:
    first = chunk_version(TITLE, BLOCKS, SETTINGS["small"], BOILERPLATE)
    second = chunk_version(TITLE, BLOCKS, SETTINGS["small"], BOILERPLATE)
    assert first == second


def test_an_empty_document_has_no_chunk() -> None:
    assert (
        chunk_version(TITLE, [{"type": "heading", "level": 1, "text": TITLE}], SETTINGS["small"])
        == []
    )


# --- Cache keys ---


def test_the_cache_key_changes_with_model_content_and_prompt_version() -> None:
    base = cache_key(ROLE, "ollama:bge-m3", text_hash("text"))
    assert base == cache_key(ROLE, "ollama:bge-m3", text_hash("text"))
    assert base != cache_key(ROLE, "ollama:other", text_hash("text"))
    assert base != cache_key(ROLE, "ollama:bge-m3", text_hash("text "))
    assert base != cache_key(ROLE, "ollama:bge-m3", text_hash("text"), "v2")
    assert base != cache_key("extract", "ollama:bge-m3", text_hash("text"))
    assert len(base) == 64


def test_the_chunk_hash_is_the_cache_content_hash() -> None:
    piece = chunk_version(TITLE, BLOCKS, SETTINGS["large"], BOILERPLATE)[0]
    assert piece.content_hash == text_hash(piece.text)


# --- Re-index and embed logic ---


def test_same_chunks_means_same_positions_and_hashes() -> None:
    pieces = chunk_version(TITLE, BLOCKS, ChunkSetting("tiny", 60), BOILERPLATE)
    stored = [(piece.position, piece.content_hash) for piece in reversed(pieces)]
    assert same_chunks(stored, pieces)
    assert not same_chunks(stored[1:], pieces)
    assert not same_chunks([], pieces)
    assert same_chunks([], [])
    changed = [*stored[:-1], (stored[-1][0], "0" * 64)]
    assert not same_chunks(changed, pieces)


def test_an_edit_changes_only_the_chunks_it_touches() -> None:
    setting = ChunkSetting("tiny", 60)
    edited = [dict(block) for block in BLOCKS]
    edited[6] = {"type": "list", "items": ["Parquet floors", "Air conditioning"]}
    before = {p.content_hash for p in chunk_version(TITLE, BLOCKS, setting, BOILERPLATE)}
    after = {p.content_hash for p in chunk_version(TITLE, edited, setting, BOILERPLATE)}
    assert len(before - after) == 1
    assert len(after - before) == 1


def test_missing_skips_cached_and_repeated_hashes_and_keeps_order() -> None:
    rows = [("a", "A"), ("b", "B"), ("a", "A again"), ("c", "C"), ("d", "D")]
    assert missing(rows, {"c"}) == [("a", "A"), ("b", "B"), ("d", "D")]
    assert missing(rows, {"a", "b", "c", "d"}) == []


def test_batches_cover_everything_once() -> None:
    items = list(range(37))
    parts = list(batches(items, 16))
    assert [len(part) for part in parts] == [16, 16, 5]
    assert [item for part in parts for item in part] == items


def test_vector_literal_is_what_pgvector_reads() -> None:
    assert vector_literal([0.5, -1, 2]) == "[0.5,-1.0,2.0]"


# --- Outbox, roles, queues, autoscaler ---


def _site(test: bool, index: bool) -> Site:
    site = load_sites("config/sites.yaml").sites["isold"]
    return site.model_copy(update={"test": test, "index": IndexConfig() if index else None})


def test_only_sites_with_an_index_block_are_indexed() -> None:
    off = Settings(index_test_sites=False)
    on = Settings(index_test_sites=True)
    assert is_indexed(_site(test=False, index=True), off)
    assert not is_indexed(_site(test=False, index=False), on)
    assert not is_indexed(_site(test=True, index=True), off)
    assert is_indexed(_site(test=True, index=True), on)


def test_every_real_site_has_an_index_block() -> None:
    sites = load_sites("config/sites.yaml").sites
    assert all(site.index is not None for site in sites.values() if not site.test)


@pytest.mark.parametrize(
    ("role", "queues"),
    [
        ("pipeline", ["pipeline.index"]),
        ("embed", ["pipeline.embed", "pipeline.query"]),
        ("answer", ["pipeline.answer", "pipeline.judge"]),
    ],
)
def test_a_pipeline_worker_reads_only_its_queue(role: str, queues: list[str]) -> None:
    assert queues_for(Settings(worker_role=role)) == queues


def test_a_crawl_worker_reads_no_pipeline_queue() -> None:
    assert not any(q.startswith("pipeline.") for q in queues_for(Settings(worker_role="crawl")))


def test_the_scheduler_publishes_to_the_queue_the_workers_read() -> None:
    assert pipeline_queue("index") in queues_for(Settings(worker_role="pipeline"))
    assert pipeline_queue("embed") in queues_for(Settings(worker_role="embed"))
    assert pipeline_queue("query") in queues_for(Settings(worker_role="embed"))
    assert pipeline_queue("answer") in queues_for(Settings(worker_role="answer"))


def test_the_autoscaler_knows_the_pipeline_pools() -> None:
    settings = Settings(autoscale_pipeline_max=3, autoscale_embed_max=5, autoscale_answer_max=4)
    assert KINDS["worker-pipeline"] == "pipeline.index"
    assert KINDS["worker-embed"] == "pipeline.embed"
    assert bounds(settings, "worker-pipeline") == (1, 3)
    assert bounds(settings, "worker-embed") == (1, 5)
    assert KINDS["worker-answer"] == "pipeline.answer"
    assert bounds(settings, "worker-answer") == (1, 4)
    assert {job_table(service) for service in PIPELINE_POOLS} == {"pipeline_jobs"}
    assert job_table("worker") == "crawl_tasks"


def test_the_fake_embedder_has_the_configured_dimensions() -> None:
    model = embedding_model(Settings(embedding_provider="fake", embedding_dimensions=1024))
    assert model.dimensions == 1024
    assert len(model.embed(["x"]).vectors[0]) == 1024


# --- the dispatch cap (P14) -------------------------------------------------


def room(**values) -> int:
    from crawler.scheduler.engine import queue_room

    base = {"workers": 1, "mean_seconds": 36.0, "queued": 0, "window_seconds": 120.0}
    return queue_room(**{**base, "batch": 500, **values})


def test_slow_jobs_are_queued_only_as_far_as_the_workers_reach_in_half_the_window() -> None:
    # One worker, 36 s a job, a 120 s window: 60 s of work is one job.
    assert room() == 1
    assert room(workers=2) == 3
    assert room(workers=2, queued=3) == 0
    # A job slower than the whole window still gets one place.
    assert room(mean_seconds=500.0) == 1


def test_fast_jobs_are_held_back_only_by_the_batch_size() -> None:
    assert room(mean_seconds=0.05, workers=1) == 500
    assert room(mean_seconds=0.05, workers=1, batch=20) == 20


def test_an_unmeasured_kind_starts_with_a_few_jobs() -> None:
    from crawler.scheduler.engine import UNMEASURED_ROOM

    assert room(mean_seconds=None, workers=0) == UNMEASURED_ROOM
    assert room(mean_seconds=None, workers=0, queued=UNMEASURED_ROOM + 5) == 0


def test_no_queued_job_waits_past_half_the_lost_message_window() -> None:
    from crawler.scheduler.engine import WINDOW_SHARE

    for workers in (1, 2, 4):
        for seconds in (0.2, 3.0, 36.0, 59.0):
            queued = room(workers=workers, mean_seconds=seconds)
            # The last queued job starts after the ones before it are done.
            wait = (queued - 1) * seconds / workers
            assert wait <= 120.0 * WINDOW_SHARE


def test_the_autoscaler_counts_pipeline_work_in_the_database() -> None:
    from crawler.autoscaler.measure import WAITING
    from crawler.core import models as m

    assert set(WAITING) == {m.PENDING, m.QUEUED, m.IN_PROGRESS}
