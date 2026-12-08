"""The evaluation of P15: measures, the questions file, the runner's resume."""

from collections import Counter
from pathlib import Path

import pytest

from crawler.evaluation import measures, report, runner
from crawler.evaluation import questions as qs
from crawler.evaluation.questions import Question, Source

ROOT = Path(__file__).resolve().parents[2]


# --- Recall@5 ------------------------------------------------------------------


def test_recall_counts_expected_properties_in_the_top_five():
    ranking = ["a", "x", "b", "y", "z", "c"]
    assert measures.recall_at(["a", "b", "c"], ranking) == pytest.approx(2 / 3)
    assert measures.hit_at(["c"], ranking) is False  # sixth place is not in the top 5
    assert measures.hit_at(["c", "b"], ranking) is True


def test_recall_with_more_than_five_expected_can_reach_one():
    expected = [f"p{i}" for i in range(8)]
    assert measures.recall_at(expected, expected[:5]) == 1.0
    assert measures.recall_at(expected, ["p0", "q", "q2", "q3", "q4"]) == pytest.approx(1 / 5)


def test_recall_counts_a_property_once_and_ignores_unanswerable():
    assert measures.recall_at(["a", "a"], ["a"]) == 1.0
    assert measures.recall_at([], ["a"]) is None
    assert measures.hit_at([], ["a"]) is None


# --- Refusals on both sides ------------------------------------------------------


def test_refusals_count_both_kinds_of_mistake():
    pairs = [
        (True, True),  # unanswerable, refused: right
        (True, False),  # unanswerable, answered: wrong
        (False, False),  # answerable, answered
        (False, True),  # answerable, refused: wrong
        (False, False),
    ]
    counts = measures.refusals(pairs)
    assert counts == measures.Refusals(
        should_refuse=2, refused_right=1, answered_wrongly=1, should_answer=3, refused_wrongly=1
    )
    assert counts.refusal_rate == 0.5
    assert counts.false_refusal_rate == pytest.approx(1 / 3)
    assert measures.refusals([]).refusal_rate is None


def test_verdict_of_a_refusal_needs_no_judge():
    assert measures.verdict_for(True, True, None) == "correct"
    assert measures.verdict_for(True, False, "correct") == "wrong"
    assert measures.verdict_for(False, True, None) == "wrong"
    assert measures.verdict_for(False, False, "partly_correct") == "partly_correct"
    assert measures.verdict_for(False, False, None) is None


def test_score_agreement_and_citation_precision():
    assert measures.score(["correct", "partly_correct", "wrong", None]) == 0.5
    assert measures.agreement([("correct", "correct"), ("correct", "wrong")]) == (1, 2)
    assert measures.citation_precision([True, True, False, True]) == 0.75
    assert measures.citation_precision([]) is None


# --- The questions file ------------------------------------------------------------


def test_the_questions_file_follows_the_brief():
    _, questions = qs.load(ROOT / "eval" / "questions.json")
    assert len(questions) == 30
    assert Counter(q.category for q in questions) == {
        "single_fact": 10,
        "multi_source": 6,
        "multi_hop": 8,
        "listing": 2,
        "unanswerable": 4,
    }
    assert sum(q.lang == "ar" for q in questions) >= 6
    for q in questions:
        assert q.refuse == (q.category == "unanswerable")
        assert q.expected.strip()


def test_validate_finds_mistakes():
    bad = [
        Question("X1", "single_fact", "en", "q?", "a", refuse=True),
        Question("X1", "unknown", "fr", "q?", "a", refuse=False),
    ]
    problems = " ".join(qs.validate(bad))
    assert "same id" in problems
    assert "only unanswerable" in problems
    assert "unknown category" in problems
    assert "unknown language" in problems
    assert "needs its sources" in problems


def test_normalize_ignores_direction_marks_and_spaces():
    page = "‏٦٠٬٠٠٠ US$ / سنوي\n\nمساحة   المنطقة"
    assert qs.normalize("٦٠٬٠٠٠ US$ / سنوي مساحة المنطقة") in qs.normalize(page)


def test_expected_properties_merge_pages_of_one_listing():
    q = Question(
        "S08",
        "single_fact",
        "ar",
        "q?",
        "a",
        refuse=False,
        sources=[
            Source(635, ["x"], property="pbm:1"),
            Source(276, ["y"], property="pbm:1"),
            Source(9, ["z"]),
        ],
    )
    assert q.expected_properties == ["pbm:1", "doc:9"]


def test_check_file_marks_are_read_back():
    q = Question(
        "S01",
        "single_fact",
        "en",
        "Rent?",
        "$1",
        refuse=False,
        sources=[Source(1, ["US$1"], url="https://example.test/1", site_key="pbm")],
    )
    u = Question("U01", "unanswerable", "en", "Tyre?", "Refuse", refuse=True)
    text = qs.check_file([q, u])
    assert "> US$1" in text
    assert qs.read_marks(text) == {"S01": None, "U01": None}
    marked = text.replace("Mark: [ ] right", "Mark: [x] right", 1)
    marked = marked.replace("[ ] wrong   [ ] fix", "[ ] wrong   [x] fix", 2)
    assert qs.read_marks(marked) == {"S01": None, "U01": "fix"}  # two boxes: not decided


# --- The runner ------------------------------------------------------------------


class FakeApi:
    def __init__(self, results):
        self.results = results
        self.asked: list[str] = []
        self.next_id = 100

    def ask(self, question: str, setting: str) -> int:
        self.asked.append(question)
        self.next_id += 1
        return self.next_id

    def job(self, job_id: int) -> dict:
        return {
            "id": job_id,
            "state": "done",
            "created_at": "2026-12-08T10:00:00+00:00",
            "state_changed_at": "2026-12-08T10:00:12.5+00:00",
            "seconds": 12.0,
            "result": self.results,
        }


ANSWERED = {
    "status": "answered",
    "refusal": None,
    "answer": "It costs $700 a month [1]. Call " + " ".join(["71", "123", "456"]) + ".",
    "citations": [1],
    "sources": [
        {"n": 1, "document_id": 7, "site_key": "isold", "url": "https://x/7", "excerpt": "TEXT"}
    ],
    "retrieval": {"ranking": [{"property": "isold:7", "document_id": 7, "site_key": "isold"}]},
}


def question(qid: str = "S03", text: str = "How big is the office?") -> Question:
    return Question(qid, "single_fact", "en", text, "75 m²", refuse=False)


def test_runner_stores_no_listing_text_and_no_contact(tmp_path):
    store = runner.Store(tmp_path)
    api = FakeApi(ANSWERED)
    record = runner.Runner(api, None, store, "large", log=lambda _: None).answer(question(), {})
    assert record["end_to_end_seconds"] == 12.5
    assert "excerpt" not in record["result"]["sources"][0]
    assert "123" not in record["result"]["answer"]
    assert record["result"]["ranking"][0]["property"] == "isold:7"


def test_runner_reuses_done_answers_and_waits_for_asked_ones(tmp_path):
    store = runner.Store(tmp_path)
    api = FakeApi(ANSWERED)
    run = runner.Runner(api, None, store, "large", log=lambda _: None)
    run.run([question("S03")])
    assert len(api.asked) == 1

    run.run([question("S03")])  # same text: kept
    assert len(api.asked) == 1

    # A question asked when the run stopped: its job is waited for, not asked again.
    store.append(
        {"id": "S04", "hash": question("S04", "Q4?").text_hash, "job_id": 55, "state": "asked"}
    )
    records = run.run([question("S03"), question("S04", "Q4?")])
    assert len(api.asked) == 1
    assert records["S04"]["job_id"] == 55

    run.run([question("S03", "A new wording?")])  # changed text: asked again
    assert len(api.asked) == 2


class FakeJudges:
    def __init__(self):
        self.added = []

    def add(self, payload):
        self.added.append(payload)
        return 900 + len(self.added)

    def job(self, job_id):
        return {"id": job_id, "state": "done", "result": {"verdict": "correct", "reason": "ok"}}


def test_the_judge_grades_only_answers_to_answerable_questions(tmp_path):
    store = runner.Store(tmp_path)
    judges = FakeJudges()
    refused = {**ANSWERED, "status": "refused", "refusal": "retrieval", "answer": None}
    run = runner.Runner(FakeApi(ANSWERED), judges, store, "large", log=lambda _: None)
    records = run.run([question("S03")])
    assert records["S03"]["judge"]["verdict"] == "correct"
    assert len(judges.added) == 1
    run.run([question("S03")])  # graded already: not again
    assert len(judges.added) == 1

    unanswerable = Question("U01", "unanswerable", "en", "Tyre?", "Refuse", refuse=True)
    runner.Runner(
        FakeApi(refused), judges, runner.Store(tmp_path / "b"), "large", log=lambda _: None
    ).run([unanswerable])
    assert len(judges.added) == 1


def test_run_key_changes_with_the_setting_and_the_prompt():
    from crawler.core.settings import Settings

    settings = Settings()
    large = runner.run_config(settings, "large")
    assert runner.run_key(large) == runner.run_key(runner.run_config(settings, "large"))
    assert runner.run_key(large) != runner.run_key(runner.run_config(settings, "small"))
    assert runner.run_key(large) != runner.run_key({**large, "answer_prompt": "answer_rag.v9"})


# --- The report ------------------------------------------------------------------


def test_rows_and_summary_per_category():
    qa = question("S03")
    qa.sources = [Source(7, ["x"], property="isold:7")]
    qu = Question("U01", "unanswerable", "en", "Tyre?", "Refuse", refuse=True)
    records = {
        "S03": {
            "state": "done",
            "end_to_end_seconds": 10.0,
            "result": runner.slim(ANSWERED),
            "judge": {"verdict": "partly_correct"},
        },
        "U01": {
            "state": "done",
            "end_to_end_seconds": 1.0,
            "result": {"status": "refused", "refusal": "retrieval", "ranking": []},
        },
    }
    rows = report.question_rows([qa, qu], records)
    data = report.summary(rows)
    assert data["single_fact"]["hit5"] == 1.0
    assert data["single_fact"]["correct"] == 0.5
    assert data["unanswerable"]["refusals"].refusal_rate == 1.0
    assert data["all"]["correct"] == 0.75
    assert "Single fact" in report.table([("large", data)])


def test_hand_check_file_is_read_back():
    qa = question("S03")
    records = {"S03": {"state": "done", "result": runner.slim(ANSWERED)}}
    text = report.hand_file([qa], records, {"S03": {1: "Rent:  700 $\nper month"}})
    assert "holds it: [ ] yes   [ ] no" in text
    assert "  > Rent: 700 $ per month" in text  # the cited passage, on one line
    assert "Period: [ ] right   [ ] wrong   [ ] no period in the answer" in text
    text = text.replace("[ ] correct", "[x] correct").replace("[ ] yes", "[x] yes")
    text = text.replace("Period: [ ] right   [ ] wrong", "Period: [ ] right   [x] wrong")
    marks = report.read_hand(text)
    assert marks == {"S03": {"verdict": "correct", "period": "wrong", "citations": {1: True}}}
    rows = [{"id": "S03", "judge": "wrong"}]
    hand = report.hand_measures(rows, marks)
    assert (hand["agreeing"], hand["compared"], hand["citation_precision"]) == (0, 1, 1.0)
    assert hand["differ"] == [("S03", "wrong", "correct")]
    assert (hand["period_right"], hand["period_checked"]) == (0, 1)


def test_an_answer_without_a_period_is_not_counted_for_periods():
    marks = {
        "S01": {"verdict": "correct", "period": "none", "citations": {}},
        "S02": {"verdict": "correct", "period": "right", "citations": {}},
        "S03": {"verdict": "correct", "period": None, "citations": {}},
    }
    hand = report.hand_measures([], marks)
    assert (hand["period_right"], hand["period_checked"]) == (1, 1)


def test_hand_picks_cover_every_category_and_both_languages():
    _, questions = qs.load(ROOT / "eval" / "questions.json")
    # The rule does not look at the answers: refused or not, a question is taken.
    records = {q.id: {"state": "done", "result": {"status": "refused"}} for q in questions}
    picks = report.hand_picks(questions, records)
    assert len(picks) == 10
    assert Counter(q.category for q in picks) == Counter(report.HAND_QUOTA)
    assert {q.lang for q in picks} == {"en", "ar"}
    text = report.hand_file(questions, records)
    assert "(refused: " in text and "Cited sources:" not in text
    assert set(report.read_hand(text)) == {q.id for q in picks}


def test_disagreements_are_listed_one_by_one():
    base = {
        "asked": True,
        "category": "single_fact",
        "refused": False,
        "refusal": None,
        "hit": True,
        "recall": 1.0,
        "judge": "correct",
        "warnings": [],
        "cited_documents": [7],
        "cited_expected": 1,
    }
    rows = [
        {**base, "id": "S01"},  # nothing to report
        {**base, "id": "S02", "hit": False, "recall": 0.0},
        {**base, "id": "S03", "cited_documents": [9], "cited_expected": 0},
        {**base, "id": "S04", "judge": "wrong"},
        {**base, "id": "S05", "refused": True, "refusal": "no_valid_citation", "judge": None},
        {**base, "id": "U01", "category": "unanswerable", "judge": None},
        {**base, "id": "U02", "category": "unanswerable", "refused": True, "judge": None},
        {**base, "id": "S06", "asked": False},
    ]
    cases = dict(report.disagreements(rows))
    assert set(cases) == {"S02", "S03", "S04", "S05", "U01"}
    assert "no expected listing in the top 5" in cases["S02"]
    assert "cited documents: 9" in cases["S03"]
    assert "every expected listing is in the top 5" in cases["S04"]
    assert "refused (no_valid_citation)" in cases["S05"]
    assert cases["U01"] == "unanswerable, but answered"


def test_a_cited_source_is_expected_by_document_or_by_property():
    qa = question("S03")
    qa.sources = [Source(70, ["x"], property="isold:7")]  # another page of the same listing
    records = {"S03": {"state": "done", "result": runner.slim(ANSWERED), "judge": None}}
    row = report.question_rows([qa], records)[0]
    assert (row["cited_documents"], row["cited_expected"]) == ([7], 1)
    qa.sources = [Source(70, ["x"], property="isold:70")]
    row = report.question_rows([qa], records)[0]
    assert row["cited_expected"] == 0


def test_the_fake_judge_follows_the_judge_prompt():
    import json

    from crawler.evaluation import judge
    from crawler.models.providers.fake import scripted_answer
    from crawler.rag import prompts

    prompt = prompts.load(str(ROOT / "prompts"), judge.PROMPT_VERSION)
    right = prompt.fill(question="Rent?", expected="700$ a month", answer="It is 700$ [1].")
    wrong = prompt.fill(question="Rent?", expected="700$ a month", answer="It is 500$ [1].")
    assert judge.parse_verdict(json.loads(scripted_answer(prompt.system, right)))[0] == "correct"
    assert judge.parse_verdict(json.loads(scripted_answer(prompt.system, wrong)))[0] == "wrong"
    with pytest.raises(judge.BadVerdict):
        judge.parse_verdict({"verdict": "maybe"})


def test_questions_not_asked_yet_have_no_measures():
    qa = question("S03")
    qa.sources = [Source(7, ["x"], property="isold:7")]
    (row,) = report.question_rows([qa], {})
    assert (row["asked"], row["refused"], row["hit"], row["recall"]) == (False, None, None, None)
    assert report.summary([row])["all"]["asked"] == 0
