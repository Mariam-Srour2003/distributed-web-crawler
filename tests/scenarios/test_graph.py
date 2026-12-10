"""Reading chunks for the knowledge graph, on the running system (P16).

The editable catalogue of the test site gets an "Around" paragraph per
listing, is crawled and indexed; then `extract` jobs are added as
`crawler graph extract` adds them, and `worker-extract` runs them. In CI
the model is the fake one: it gives a NEAR fact for a capitalized name
after "near", and words in the text make it break (see
`fake_extraction`). What is checked is what the validator let into the
graph, and that every refusal is stored with its reason.

Then the graph is used and kept true: a question is answered through
it (`mode: "graph"` of `/ask`), and a listing is changed, removed and
restored on the site, after which the graph must say what the site
says now.
"""

import time
import uuid
from collections import Counter

import httpx
import pytest
from sqlalchemy import func, select

from crawler.core import models as m
from crawler.core.contacts import find_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.graph import commands as graph
from crawler.graph import ontology
from crawler.pipeline.outbox import EXTRACT

SITE = "testsite_edit"
TESTSITE = "http://testsite:8000"
API = "http://api:8000"

AROUND = {
    # A landmark of the seed and an amenity of the vocabulary: both kept.
    3: "The flat is near AUB and the building has a generator.",
    # LAU has two campuses, in Jbeil and in Beirut; this listing is in
    # Baabda. And a university that is not in the seed.
    1: "It is near LAU and next to Invented Academy. fake-extract-wrong-endpoint",
    # Not JSON, also when asked again.
    2: "It is close to AUB. fake-extract-broken",
    # Not JSON at first, right when asked again; and one invented sentence.
    4: "It is near AUB. fake-extract-broken-once fake-extract-invented",
}

pytestmark = pytest.mark.skipif(
    not get_settings().index_test_sites,
    reason="the system runs without INDEX_TEST_SITES=true: test sites are not indexed",
)


def document_id(item: int) -> int:
    with session_scope() as session:
        return session.scalars(
            select(m.Document.id).where(m.Document.url.like(f"%/edit/item/{item}"))
        ).one()


def extract_jobs(generation: int) -> list[m.PipelineJob]:
    with session_scope() as session:
        return list(
            session.scalars(
                select(m.PipelineJob)
                .join(m.Document, m.Document.id == m.PipelineJob.document_id)
                .where(
                    m.Document.site_key == SITE,
                    m.PipelineJob.kind == EXTRACT,
                    m.PipelineJob.generation == generation,
                )
                .order_by(m.PipelineJob.id)
            )
        )


def pipeline_busy(kinds: tuple[str, ...] | None = None) -> bool:
    with session_scope() as session:
        query = (
            select(m.PipelineJob.id)
            .join(m.Document, m.Document.id == m.PipelineJob.document_id)
            .where(m.Document.site_key == SITE, m.PipelineJob.state.in_(m.ACTIVE_STATES))
        )
        if kinds:
            query = query.where(m.PipelineJob.kind.in_(kinds))
        return bool(session.scalar(query.limit(1)))


def wait_until_idle(what: str, timeout: float = 180) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not pipeline_busy():
            return
        time.sleep(0.5)
    raise AssertionError(f"{what}: pipeline jobs still running after {timeout} s")


def read_chunks(generation: int) -> dict[str, int]:
    """Add the extract jobs of one generation and wait for them."""
    added = graph.enqueue_extract(generation=generation)
    wait_until_idle(f"extract jobs of generation {generation}")
    return added


def next_generation() -> int:
    with session_scope() as session:
        return (
            session.scalar(
                select(func.coalesce(func.max(m.PipelineJob.generation), 0)).where(
                    m.PipelineJob.kind == EXTRACT
                )
            )
            + 1
        )


def model_edges(item: int) -> list[tuple[str, str, dict]]:
    """(edge type, target key, properties) of the model's edges of one listing."""
    with session_scope() as session:
        source = session.scalar(
            select(m.KgNode.id).where(
                m.KgNode.type == ontology.LISTING, m.KgNode.key == str(document_id(item))
            )
        )
        rows = session.execute(
            select(m.KgEdge.type, m.KgNode.key, m.KgEdge.properties)
            .join(m.KgNode, m.KgNode.id == m.KgEdge.target_id)
            .where(m.KgEdge.source_id == source, m.KgEdge.origin == ontology.MODEL)
            .order_by(m.KgEdge.type, m.KgNode.key)
        )
        return [tuple(row) for row in rows]


def rejects(item: int) -> Counter:
    with session_scope() as session:
        return Counter(
            session.scalars(
                select(m.KgReject.reason).where(m.KgReject.document_id == document_id(item))
            )
        )


@pytest.fixture(scope="module")
def read(module_system):
    """The catalogue with its "Around" paragraphs, crawled, indexed and read once."""
    module_system.forget(SITE)
    for item, around in AROUND.items():
        httpx.post(
            f"{TESTSITE}/__edit", params={"item": item, "around": around}, timeout=10
        ).raise_for_status()
    module_system.crawl(SITE)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        with session_scope() as session:
            chunks = session.scalar(
                select(m.Chunk.id).where(m.Chunk.site_key == SITE, m.Chunk.active).limit(1)
            )
        if chunks and not pipeline_busy():
            break
        time.sleep(0.5)
    else:
        raise AssertionError("the catalogue was not indexed within 180 s")
    graph.seed_graph()
    graph.build_graph(SITE)
    generation = next_generation()
    return {"generation": generation, "added": read_chunks(generation)}


def test_every_chunk_that_says_where_it_is_gets_one_extract_job(read):
    jobs = extract_jobs(read["generation"])
    assert len(jobs) >= len(AROUND)
    assert len({job.payload["chunk_id"] for job in jobs}) == len(jobs)
    assert all(job.setting.startswith(get_settings().graph_setting + "#") for job in jobs)
    assert all(job.state == m.DONE for job in jobs), [(job.state, job.detail) for job in jobs]
    # A second call adds nothing: one job per chunk and generation.
    assert graph.enqueue_extract(generation=read["generation"])["jobs_added"] == 0


def test_a_valid_fact_becomes_an_edge_with_its_evidence(read):
    edges = model_edges(3)
    assert (ontology.NEAR, "aub", {"distance": "near"}) in edges
    assert (ontology.HAS_AMENITY, "generator", {}) in edges
    with session_scope() as session:
        evidence = session.execute(
            select(m.KgEvidence, m.Chunk, m.KgEdge.type)
            .join(m.KgEdge, m.KgEdge.id == m.KgEvidence.edge_id)
            .join(m.Chunk, m.Chunk.id == m.KgEvidence.chunk_id)
            .where(
                m.KgEvidence.document_id == document_id(3),
                m.KgEdge.origin == ontology.MODEL,
            )
        ).all()
        assert evidence
        for row, chunk, _edge_type in evidence:
            # The chunk, the version and the passage; the passage is in the chunk.
            assert row.version_id == chunk.version_id and row.extraction_id is not None
            assert row.passage.lower() in chunk.text.lower()
            assert not find_contacts(row.passage)
        assert "near AUB" in {row.passage for row, _chunk, edge in evidence if edge == "NEAR"}


def test_a_refused_fact_is_stored_with_its_reason_and_makes_no_edge(read):
    """Item 1: a landmark elsewhere, a name that is not in the seed, a wrong endpoint."""
    assert [edge for edge in model_edges(1) if edge[0] == ontology.NEAR] == []
    found = rejects(1)
    assert found["wrong_place"] == 1, found
    assert found["landmark_not_in_seed"] == 1, found
    assert found["wrong_endpoint"] == 1, found
    with session_scope() as session:
        stored = session.scalars(
            select(m.KgReject).where(
                m.KgReject.document_id == document_id(1),
                m.KgReject.reason == "landmark_not_in_seed",
            )
        ).one()
        assert stored.level == "item" and stored.item["name"] == "Invented Academy"
        assert stored.chunk_id is not None and stored.version_id is not None
    # The job itself succeeded: a refused fact is a result, not a failure.
    jobs = [job for job in extract_jobs(read["generation"]) if job.document_id == document_id(1)]
    assert {job.outcome for job in jobs} == {"extracted"}


def test_an_output_that_is_not_json_is_asked_again_once_then_rejected(read):
    """Item 2: broken twice. Item 4: broken once, then right."""
    with session_scope() as session:
        broken = session.scalars(
            select(m.KgExtraction)
            .join(m.Chunk, m.Chunk.content_hash == m.KgExtraction.content_hash)
            .where(m.Chunk.document_id == document_id(2), m.Chunk.text.contains("fake-extract"))
        ).all()
        assert broken and all((row.valid, row.calls) == (False, 2) for row in broken)
        mended = session.scalars(
            select(m.KgExtraction)
            .join(m.Chunk, m.Chunk.content_hash == m.KgExtraction.content_hash)
            .where(m.Chunk.document_id == document_id(4), m.Chunk.text.contains("fake-extract"))
        ).all()
        assert mended and all((row.valid, row.calls) == (True, 2) for row in mended)
    assert rejects(2)["invalid_output"] >= 1
    assert [edge for edge in model_edges(2) if edge[0] == ontology.NEAR] == []
    outcomes = {
        job.outcome
        for job in extract_jobs(read["generation"])
        if job.document_id == document_id(2) and "rejects 1" in (job.detail or "")
    }
    assert "rejected" in outcomes
    # Item 4 got its edge on the second call; the invented sentence was refused.
    assert (ontology.NEAR, "aub", {"distance": "near"}) in model_edges(4)
    assert rejects(4)["evidence_not_in_chunk"] == 1


def test_reading_the_same_chunks_again_calls_no_model(read):
    """A new generation of jobs is answered from `kg_extractions`."""
    with session_scope() as session:
        calls_before = session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0)))
        edges_before = session.scalar(select(func.count()).select_from(m.KgEdge))
        rejects_before = session.scalar(select(func.count()).select_from(m.KgReject))
    generation = next_generation()
    assert read_chunks(generation)["jobs_added"] == len(extract_jobs(read["generation"]))
    jobs = extract_jobs(generation)
    assert all(job.state == m.DONE and "model calls 0" in job.detail for job in jobs), [
        job.detail for job in jobs
    ]
    with session_scope() as session:
        assert session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0))) == calls_before
        assert session.scalar(select(func.count()).select_from(m.KgEdge)) == edges_before
        assert session.scalar(select(func.count()).select_from(m.KgReject)) == rejects_before


# --- Graph mode of /ask ------------------------------------------------------


@pytest.fixture(scope="module")
def viewer() -> httpx.Client:
    settings = get_settings()
    response = httpx.post(
        f"{API}/auth/login",
        json={"username": settings.viewer_username, "password": settings.viewer_password},
        timeout=10,
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return httpx.Client(base_url=API, headers={"Authorization": f"Bearer {token}"}, timeout=60)


def ask_graph(client: httpx.Client, question: str, timeout: float = 120) -> dict:
    """Ask through the API in graph mode and wait for the job."""
    response = client.post("/ask", json={"question": question, "site": SITE, "mode": "graph"})
    assert response.status_code == 202, response.text
    job_id = response.json()["id"]
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        job = client.get(f"/ask/{job_id}").json()
        if job["state"] in ("done", "dead"):
            return job
        time.sleep(0.3)
    raise AssertionError(f"question {job_id} not finished after {timeout} s")


def test_a_question_about_a_landmark_is_answered_through_its_near_edges(read, viewer):
    done = ask_graph(viewer, "Which apartments are near AUB, and what is the rent?")
    assert done["state"] == "done", done["last_error"]
    result = done["result"]
    assert (result["mode"], result["status"]) == ("graph", "answered"), result
    path = result["graph"]
    assert path["sources_from"] == "graph"
    assert [(e["type"], e["key"], e["role"]) for e in path["entities"] if e["type"] == "Landmark"]
    assert ("Landmark", "aub", "anchor") in [
        (e["type"], e["key"], e["role"]) for e in path["entities"]
    ]
    assert path["steps"][0]["edge"] == ontology.NEAR and path["steps"][0]["listings"] >= 2
    # Every source is a listing with a NEAR edge to AUB, and shows the
    # words of the listing that the edge was taken from.
    wanted = {document_id(3), document_id(4)}
    assert {source["document_id"] for source in result["sources"]} == wanted
    for source in result["sources"]:
        assert source["found_by"] == ["graph"]
        near = [fact for fact in source["graph"] if fact["edge"] == ontology.NEAR]
        assert near and "near AUB" in near[0]["evidence"]
    # The same checks as in mode rag: the citations are sources.
    assert result["citations"] and set(result["citations"]) <= {s["n"] for s in result["sources"]}
    assert not find_contacts(result["answer"])


def test_an_amenity_alone_never_selects_listings(read, viewer):
    """HAS_AMENITY is incomplete: the text search finds, the edge only marks."""
    done = ask_graph(viewer, "Which apartment has a generator in the building?")
    result = done["result"]
    path = result["graph"]
    assert path["sources_from"] == "text" and path["steps"] == []
    assert any(e["type"] == "Amenity" and e["role"] == "mark" for e in path["entities"])
    assert any("incomplete" in note for note in path["notes"])
    assert all("text" in source["found_by"] for source in result["sources"])
    marked = [
        source["document_id"]
        for source in result["sources"]
        if any(fact["edge"] == ontology.HAS_AMENITY for fact in source["graph"])
    ]
    assert marked == [document_id(3)] or document_id(3) not in {
        source["document_id"] for source in result["sources"]
    }


def test_a_place_the_graph_knows_with_no_listing_is_refused_without_the_model(read, viewer):
    done = ask_graph(viewer, "What is the rent of an apartment in Tyre?")
    result = done["result"]
    assert (result["status"], result["refusal"]) == ("refused", "graph"), result
    assert result["model"] is None and result["sources"] == []
    assert result["graph"]["sources_from"] == "none"


# --- The graph follows the site ----------------------------------------------


def index_jobs(item: int) -> list[m.PipelineJob]:
    with session_scope() as session:
        return list(
            session.scalars(
                select(m.PipelineJob)
                .where(
                    m.PipelineJob.document_id == document_id(item), m.PipelineJob.kind == "index"
                )
                .order_by(m.PipelineJob.id)
            )
        )


def crawl_and_settle(system, what: str) -> None:
    system.crawl(SITE)
    # The index job is added by the outbox a moment after the crawl ends.
    time.sleep(3)
    wait_until_idle(what)


def listing_node(item: int) -> int | None:
    with session_scope() as session:
        return session.scalar(
            select(m.KgNode.id).where(
                m.KgNode.type == ontology.LISTING, m.KgNode.key == str(document_id(item))
            )
        )


def test_a_changed_page_loses_the_edge_whose_only_evidence_is_gone(read, module_system):
    """Item 3 said "near AUB" and "generator". The site drops the first."""
    assert (ontology.NEAR, "aub", {"distance": "near"}) in model_edges(3)
    with session_scope() as session:
        calls_before = session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0)))
    httpx.post(
        f"{TESTSITE}/__edit",
        # A reference no earlier run used, so the text is not in the cache.
        params={
            "item": 3,
            "around": f"The building has a generator and a parking. Ref {uuid.uuid4().hex[:8]}.",
        },
        timeout=10,
    ).raise_for_status()
    crawl_and_settle(module_system, "the changed page")

    edges = model_edges(3)
    assert [edge for edge in edges if edge[0] == ontology.NEAR] == [], edges
    assert (ontology.HAS_AMENITY, "generator", {}) in edges
    assert (ontology.HAS_AMENITY, "parking", {}) in edges
    with session_scope() as session:
        # What is left stands on the new version only.
        current = session.scalar(
            select(m.DocumentVersion.id)
            .join(m.Document, m.Document.id == m.DocumentVersion.document_id)
            .where(
                m.Document.id == document_id(3),
                m.DocumentVersion.version == m.Document.current_version,
            )
        )
        versions = set(
            session.scalars(
                select(m.KgEvidence.version_id).where(m.KgEvidence.document_id == document_id(3))
            )
        )
        assert versions == {current}
        # The landmark itself comes from the checked seed and stays.
        assert session.scalar(
            select(m.KgNode.id).where(m.KgNode.type == ontology.LANDMARK, m.KgNode.key == "aub")
        )
        # The new text was read by the model: it had not been seen before.
        assert session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0))) > calls_before
    assert "graph" in (index_jobs(3)[-1].detail or "")
    # Item 4 was not touched and keeps its edge.
    assert (ontology.NEAR, "aub", {"distance": "near"}) in model_edges(4)


def test_a_removed_listing_leaves_the_graph_and_comes_back_from_the_cache(read, module_system):
    assert listing_node(4) is not None
    httpx.post(f"{TESTSITE}/__remove", params={"item": 4}, timeout=10).raise_for_status()
    for _ in range(get_settings().removal_missing_crawls):
        module_system.crawl(SITE)
    time.sleep(3)
    wait_until_idle("the removed page")
    with session_scope() as session:
        page = session.scalars(
            select(m.Page)
            .join(m.Document, m.Document.page_id == m.Page.id)
            .where(m.Document.id == document_id(4))
        ).one()
        assert page.state == "removed"
        # No edge and no evidence of the listing is left, and its node is gone.
        assert not session.scalar(
            select(func.count())
            .select_from(m.KgEvidence)
            .where(m.KgEvidence.document_id == document_id(4))
        )
    assert listing_node(4) is None

    with session_scope() as session:
        calls_before = session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0)))
    httpx.post(f"{TESTSITE}/__restore", params={"item": 4}, timeout=10).raise_for_status()
    crawl_and_settle(module_system, "the page that came back")
    assert listing_node(4) is not None
    assert (ontology.NEAR, "aub", {"distance": "near"}) in model_edges(4)
    with session_scope() as session:
        # Same text as before: the stored answer of the model was used.
        assert session.scalar(select(func.coalesce(func.max(m.ModelCall.id), 0))) == calls_before
