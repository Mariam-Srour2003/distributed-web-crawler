"""Hybrid search and cited answers on the running system (P14).

The editable catalogue of the test site is crawled and indexed; then the
API is asked as the UI asks it. In CI the models are the fake ones: the
fake embedder's vectors are random (so `RAG_MAX_DISTANCE=2` lets every
question reach the model), and the fake LLM cites the sources that share
the question's words. Words in a question make the fake LLM fail once or
always, so the retries and the dead-letter list are seen end to end.
"""

import time
import uuid

import httpx
import pytest
from sqlalchemy import select

from crawler.core import models as m
from crawler.core.contacts import find_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.rag import answer

API = "http://api:8000"
SITE = "testsite_edit"

pytestmark = pytest.mark.skipif(
    not get_settings().index_test_sites,
    reason="the system runs without INDEX_TEST_SITES=true: test sites are not indexed",
)


def sign_in(username: str, password: str) -> httpx.Client:
    response = httpx.post(
        f"{API}/auth/login", json={"username": username, "password": password}, timeout=10
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return httpx.Client(base_url=API, headers={"Authorization": f"Bearer {token}"}, timeout=60)


@pytest.fixture(scope="module")
def admin() -> httpx.Client:
    settings = get_settings()
    return sign_in(settings.admin_username, settings.admin_password)


@pytest.fixture(scope="module")
def viewer() -> httpx.Client:
    settings = get_settings()
    return sign_in(settings.viewer_username, settings.viewer_password)


def site_pipeline_busy() -> bool:
    with session_scope() as session:
        return bool(
            session.scalar(
                select(m.PipelineJob.id)
                .join(m.Document, m.Document.id == m.PipelineJob.document_id)
                .where(m.Document.site_key == SITE, m.PipelineJob.state.in_(m.ACTIVE_STATES))
                .limit(1)
            )
        )


@pytest.fixture(scope="module")
def indexed(module_system):
    """The catalogue crawled, cut into chunks and embedded."""
    module_system.forget(SITE)
    module_system.crawl(SITE)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        with session_scope() as session:
            chunks = session.scalar(
                select(m.Chunk.id).where(m.Chunk.site_key == SITE, m.Chunk.active).limit(1)
            )
        if chunks and not site_pipeline_busy():
            return
        time.sleep(0.5)
    raise AssertionError("the catalogue was not indexed within 180 s")


def ask(client: httpx.Client, question: str, **body) -> dict:
    response = client.post("/ask", json={"question": question, "site": SITE, **body})
    assert response.status_code == 202, response.text
    return response.json()


def wait_answer(client: httpx.Client, job_id: int, timeout: float = 120) -> dict:
    deadline = time.monotonic() + timeout
    states = []
    while time.monotonic() < deadline:
        job = client.get(f"/ask/{job_id}").json()
        if not states or states[-1] != job["state"]:
            states.append(job["state"])
        if job["state"] in ("done", "dead"):
            job["seen_states"] = states
            return job
        time.sleep(0.3)
    raise AssertionError(f"question {job_id} not finished after {timeout} s: {states}")


def unique(text: str) -> str:
    """A question no earlier run asked: the fake's fail-once mark is per prompt."""
    return f"{text} (run {uuid.uuid4().hex[:8]})"


# --- hybrid search ----------------------------------------------------------------


def test_hybrid_search_fuses_both_sides_and_shows_each_side_s_scores(viewer, indexed):
    page = viewer.get(
        "/search/hybrid", params={"q": "apartment for rent in Zahle", "site": SITE}
    ).json()
    assert page["vector"]["used"] is True
    assert page["vector"]["source"] in ("job", "cache")
    assert page["sites"] == [SITE] and page["k"] == 60
    items = page["items"]
    assert items, page
    # One hit per document (the catalogue has no language variants).
    assert len({item["document_id"] for item in items}) == len(items)
    # The keyword side finds the Zahle listing first.
    assert items[0]["url"].endswith("/edit/item/4")
    assert items[0]["keywords"]["position"] == 1
    for item in items:
        expected = sum(
            1 / (page["k"] + side["position"])
            for side in (item["keywords"], item["vectors"])
            if side["position"] is not None
        )
        assert item["rrf_score"] == pytest.approx(expected, abs=1e-6)
        assert item["chunk_id"] is not None and item["excerpt"]
        assert not find_contacts(item["excerpt"]), item["excerpt"]
    scores = [item["rrf_score"] for item in items]
    assert scores == sorted(scores, reverse=True)


def test_a_repeated_search_reads_its_vector_from_the_cache(viewer, indexed):
    query = unique("quiet apartment with parking")
    first = viewer.get("/search/hybrid", params={"q": query, "site": SITE}).json()
    assert first["vector"]["source"] == "job" and first["vector"]["job_id"]
    again = viewer.get("/search/hybrid", params={"q": f"  {query} ", "site": SITE}).json()
    assert again["vector"] == {**again["vector"], "source": "cache", "job_id": None}
    with session_scope() as session:
        job = session.get(m.PipelineJob, first["vector"]["job_id"])
        assert (job.kind, job.state, job.outcome) == ("query", "done", "embedded")
        calls = session.scalars(select(m.ModelCall.role).where(m.ModelCall.job_id == job.id)).all()
    assert calls == ["query"]


def test_hybrid_search_needs_a_sign_in_and_a_known_site(viewer):
    assert httpx.get(f"{API}/search/hybrid", params={"q": "x"}, timeout=10).status_code == 401
    assert viewer.get("/search/hybrid", params={"q": "x", "site": "nowhere"}).status_code == 404


# --- answers ----------------------------------------------------------------------


def test_an_answer_cites_only_retrieved_chunks(viewer, indexed):
    job = ask(viewer, "What is the rent of the apartment in Zahle?")
    assert job["state"] == "pending" and job["result"] is None
    done = wait_answer(viewer, job["id"])
    result = done["result"]
    assert done["state"] == "done", done
    assert result["status"] == "answered", result
    assert result["prompt"] == answer.PROMPT_VERSION and result["model"] == "fake:llm"
    sources = {source["n"]: source for source in result["sources"]}
    assert result["citations"] and set(result["citations"]) <= set(sources)
    assert sources[result["citations"][0]]["url"].endswith("/edit/item/4")
    for number in result["citations"]:
        assert f"[{number}]" in result["answer"]
    with session_scope() as session:
        cited_chunks = session.scalars(
            select(m.Chunk).where(m.Chunk.id.in_([s["chunk_id"] for s in sources.values()]))
        ).all()
        roles = session.scalars(
            select(m.ModelCall.role).where(m.ModelCall.job_id == job["id"])
        ).all()
    assert len(cited_chunks) == len(sources)
    assert all(chunk.active and chunk.site_key == SITE for chunk in cited_chunks)
    assert sorted(roles) in (["answer"], ["answer", "query"])
    assert not find_contacts(str(result)), "an answer holds a contact detail"


def test_a_question_the_sources_do_not_answer_is_refused(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, "Where can a helicopter land?")["id"])
    result = done["result"]
    assert result["status"] == "refused" and result["refusal"] == "model"
    assert result["answer"] is None and result["citations"] == []


def test_an_answer_whose_citations_are_all_invalid_is_not_shown(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, "fake-bad-citation apartment in Zahle")["id"])
    result = done["result"]
    assert result["status"] == "refused" and result["refusal"] == "no_valid_citation"
    assert result["answer"] is None and result["dropped_citations"] == [99]


def test_an_answer_without_markers_is_asked_again_then_refused(viewer, indexed):
    # Entry #76: the model's list named every source, the text none.
    done = wait_answer(viewer, ask(viewer, "fake-no-marker apartment in Zahle")["id"])
    result = done["result"]
    assert result["status"] == "refused" and result["refusal"] == "no_valid_citation"
    assert result["citations"] == [] and result["model_calls"] == 2
    assert "marker" in result["retry"]["problems"][0]


def test_an_answer_that_gets_its_markers_when_asked_again_is_shown(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, "fake-no-marker-once apartment in Zahle")["id"])
    result = done["result"]
    assert result["status"] == "answered", result
    assert result["model_calls"] == 2 and result["citations"]
    assert result["retry"]["first_answer"] == "There is one listing."


def test_a_figure_no_cited_source_holds_is_shown_with_a_warning(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, "fake-bad-figure apartment in Zahle")["id"])
    result = done["result"]
    assert result["status"] == "answered" and result["model_calls"] == 2
    assert [item["figure"] for item in result["figure_warnings"]] == ["987,654"]


def test_contact_details_in_an_answer_are_removed_before_it_is_stored(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, "fake-contact apartment in Zahle")["id"])
    result = done["result"]
    assert result["contacts_removed"] == 1
    assert find_contacts(result["answer"]) == []
    assert find_contacts(result["model_text"]) == []


def test_a_failed_model_call_is_retried_and_then_answers(viewer, indexed):
    done = wait_answer(viewer, ask(viewer, unique("fake-fail-once apartment in Zahle"))["id"])
    assert done["state"] == "done", done
    assert done["attempts"] == 1, done  # one failed attempt was counted
    assert "the fake model fails once" in (done["last_error"] or "")
    assert done["result"]["status"] == "answered"


def test_a_model_that_keeps_failing_sends_the_question_to_the_dead_letter_list(viewer, indexed):
    job = ask(viewer, unique("fake-fail-always apartment in Zahle"))
    done = wait_answer(viewer, job["id"], timeout=180)
    assert done["state"] == "dead", done
    assert done["attempts"] == get_settings().max_attempts
    assert done["result"] is None
    with session_scope() as session:
        letters = session.scalars(
            select(m.PipelineDeadLetter).where(m.PipelineDeadLetter.job_id == job["id"])
        ).all()
    assert [(letter.kind, letter.document_id) for letter in letters] == [("answer", None)]
    assert "the fake model was asked to fail" in letters[0].last_error


def test_a_viewer_reads_only_their_own_questions(admin, viewer, indexed):
    mine = ask(viewer, "Is there an apartment in Jounieh?")
    theirs = ask(admin, "Is there an apartment in Hadath?")
    assert viewer.get(f"/ask/{theirs['id']}").status_code == 404
    assert admin.get(f"/ask/{mine['id']}").status_code == 200
    assert viewer.get("/ask/999999999").status_code == 404
    wait_answer(viewer, mine["id"])
    wait_answer(admin, theirs["id"])


def test_ask_checks_its_request(viewer):
    assert viewer.post("/ask", json={"question": "x?"}).status_code == 422
    assert viewer.post("/ask", json={"question": "Any flat?", "mode": "graph"}).status_code == 422
    assert viewer.post("/ask", json={"question": "Any flat?", "site": "nowhere"}).status_code == 404
    assert httpx.post(f"{API}/ask", json={"question": "Any flat?"}, timeout=10).status_code == 401
