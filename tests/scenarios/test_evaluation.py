"""The evaluation runner on the running system, with the fake models (P15).

Two questions about the editable test catalogue go through the API as
the evaluation asks them; the answer is graded by a `judge` job on the
answer worker; a second run asks nothing again.
"""

import time

import pytest
from sqlalchemy import select

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.evaluation import commands, judge, report, runner
from crawler.evaluation.questions import Question, Source

API = "http://api:8000"
SITE = "testsite_edit"

pytestmark = pytest.mark.skipif(
    not get_settings().index_test_sites,
    reason="the system runs without INDEX_TEST_SITES=true: test sites are not indexed",
)


@pytest.fixture(scope="module")
def indexed(module_system):
    module_system.forget(SITE)
    module_system.crawl(SITE)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        with session_scope() as session:
            chunk = session.scalar(
                select(m.Chunk.id).where(m.Chunk.site_key == SITE, m.Chunk.active).limit(1)
            )
            busy = session.scalar(
                select(m.PipelineJob.id)
                .join(m.Document, m.Document.id == m.PipelineJob.document_id)
                .where(m.Document.site_key == SITE, m.PipelineJob.state.in_(m.ACTIVE_STATES))
                .limit(1)
            )
        if chunk and not busy:
            return
        time.sleep(0.5)
    raise AssertionError("the catalogue was not indexed within 180 s")


def zahle_property() -> str:
    with session_scope() as session:
        document = session.execute(
            select(m.Document.id, m.Document.variant_group)
            .join(
                m.DocumentVersion,
                (m.DocumentVersion.document_id == m.Document.id)
                & (m.DocumentVersion.version == m.Document.current_version),
            )
            .where(m.Document.site_key == SITE, m.DocumentVersion.text.ilike("%zahle%"))
            .limit(1)
        ).one()
    return document.variant_group or f"doc:{document.id}"


class CountingApi(runner.HttpApi):
    asked = 0

    def ask(self, question: str, setting: str) -> int:
        CountingApi.asked += 1
        return super().ask(question, setting)


def test_the_runner_asks_through_the_api_grades_and_resumes(indexed, tmp_path):
    settings = get_settings()
    zahle = Question(
        "S01",
        "single_fact",
        "en",
        "What is the rent of the apartment in Zahle?",
        "The apartment in Zahle; its rent as the listing gives it.",
        refuse=False,
        sources=[Source(0, ["Zahle"], property=zahle_property())],
    )
    nowhere = Question(
        "U01", "unanswerable", "en", "Where can a helicopter land?", "Refuse", refuse=True
    )
    api = CountingApi(API, settings.admin_username, settings.admin_password, site=SITE)
    store = runner.Store(tmp_path)
    run = runner.Runner(
        api,
        runner.DatabaseJudges(),
        store,
        settings.rag_setting,
        poll_seconds=0.3,
        timeout_seconds=120,
        log=print,
    )

    records = run.run([zahle, nowhere])

    answered = records["S01"]
    assert answered["state"] == "done"
    assert answered["result"]["status"] == "answered"
    assert answered["result"]["citations"]
    assert answered["result"]["ranking"], "the fused ranking is stored for Recall@5"
    assert answered["judge"]["verdict"] in judge.VERDICTS
    assert answered["judge"]["model"] == "fake:llm"
    assert records["U01"]["result"]["status"] == "refused"
    assert records["U01"]["judge"] is None  # a refusal is not sent to the judge

    rows = report.question_rows([zahle, nowhere], records)
    assert rows[0]["hit"] is True, rows[0]
    assert report.summary(rows)["unanswerable"]["refusals"].refusal_rate == 1.0

    # The hand-check file quotes the passages the answer cites, read from the database.
    passages = commands.cited_passages([zahle, nowhere], records)
    assert set(passages["S01"]) == set(answered["result"]["citations"])
    assert all(text.strip() for text in passages["S01"].values())
    assert passages["U01"] == {}
    hand = report.hand_file([zahle, nowhere], records, passages)
    assert "  > " in hand and "(refused: " in hand

    with session_scope() as session:
        kinds = session.scalars(
            select(m.PipelineJob.kind).where(
                m.PipelineJob.id.in_([answered["job_id"], answered["judge"]["job_id"]])
            )
        ).all()
    assert sorted(kinds) == ["answer", "judge"]

    asked = CountingApi.asked
    again = run.run([zahle, nowhere])
    assert CountingApi.asked == asked, "a second run with the same settings asks nothing"
    assert again["S01"]["job_id"] == answered["job_id"]
