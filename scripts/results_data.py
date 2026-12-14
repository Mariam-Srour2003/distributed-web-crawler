"""Write the Results page's data from the committed evaluation runs.

The UI image holds no `eval/` folder, so the page reads one JSON file
inside `ui/src/data/`, written by this script from `eval/questions.json`,
`eval/results/*` and `eval/extra/link-layer/*` with the same code that
writes each run's `report.md` (`crawler.evaluation.report`). No figure is
typed by hand: `tests/unit/test_results_data.py` fails when the file and
the result files disagree.

    python scripts/results_data.py           # write the file
    python scripts/results_data.py --check   # exit 1 if it is out of date
"""

import json
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from crawler.core.contacts import find_contacts  # noqa: E402
from crawler.evaluation import measures  # noqa: E402
from crawler.evaluation.questions import CATEGORIES, load  # noqa: E402
from crawler.evaluation.report import (  # noqa: E402
    HAND,
    hand_measures,
    load_run,
    question_rows,
    read_hand,
    summary,
)

OUT = ROOT / "ui" / "src" / "data" / "results.json"
# The three figures of the Home page, small, so Home does not load every stored answer.
OUT_HOME = ROOT / "ui" / "src" / "data" / "results-home.json"
RESULTS = ROOT / "eval" / "results"
LINK = ROOT / "eval" / "extra" / "link-layer"

# The runs the page shows, in its order, with the role each one plays.
RUNS = [
    ("rag", "large-b5ec7f7997"),
    ("small", "small-b2cd4286a7"),
    ("graph1", "graph-large-d937523658"),
    ("graph2", "graph-large-3e8f4b8104"),
    ("rerankOff", "large-2bf7804ddc"),
    ("rerankOn", "large-5cfd96b887"),
]


def pct(value: float | None) -> int | None:
    """A share as the reports print it (`report._pct`), so the page and the reports agree."""
    return None if value is None else int(f"{value * 100:.0f}")


def one(value: float | None) -> float | None:
    return None if value is None else float(f"{value:.1f}")


def seconds(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"mean": None, "median": None}
    return {"mean": one(statistics.mean(values)), "median": one(statistics.median(values))}


def clean(text: str | None, where: str) -> str | None:
    """Stored answers went through the contact scan; scan them again before they ship."""
    if text and find_contacts(text):
        raise SystemExit(f"contact details in {where}: not written")
    return text


def run_data(role: str, folder: Path, questions: list[Any]) -> dict[str, Any]:
    run, records = load_run(folder)
    config = run["config"]
    rows = question_rows(questions, records)
    data = summary(rows)
    categories = {}
    for name, part in data.items():
        refusals = part["refusals"]
        categories[name] = {
            "questions": part["questions"],
            "recall5": pct(part["recall5"]),
            "hit5": pct(part["hit5"]),
            "score": pct(part["correct"]),
            "judged": part["judged"],
            "correct": sum(
                1
                for r in rows
                if (name == "all" or r["category"] == name) and r["verdict"] == "correct"
            ),
            "refusedRight": refusals.refused_right,
            "shouldRefuse": refusals.should_refuse,
            "refusedWrongly": refusals.refused_wrongly,
            "shouldAnswer": refusals.should_answer,
            "seconds": seconds(part["seconds"]),
        }
    multi = [r for r in rows if r["category"] == "multi_hop"]
    job = [r.get("job_seconds") for r in records.values() if r.get("job_seconds") is not None]
    rerank = [
        ((r.get("result") or {}).get("seconds") or {}).get("rerank")
        for r in records.values()
        if r.get("state") == "done"
    ]
    rerank = [value for value in rerank if value is not None]
    # The sum of the job's own step timings (embed, retrieve, re-rank, model): the
    # re-ranker comparison's measure (D-133), as the end-to-end time of the run
    # without the re-ranker holds a 47-minute wait of one job.
    steps = [
        sum(((r.get("result") or {}).get("seconds") or {}).values())
        for r in records.values()
        if r.get("state") == "done" and (r.get("result") or {}).get("seconds")
    ]
    hand = None
    hand_path = folder / HAND
    if hand_path.exists():
        marks = read_hand(hand_path.read_text(encoding="utf-8"))
        measured = hand_measures(rows, marks)
        if measured["checked"]:
            by_id = {r["id"]: r for r in rows}
            ten = [qid for qid, mark in marks.items() if mark["verdict"]]
            verdicts = [marks[qid]["verdict"] for qid in ten]
            cites = [held for mark in marks.values() for held in mark["citations"].values()]
            hand = {
                "checked": measured["checked"],
                "questions": ten,
                "byHand": {v: verdicts.count(v) for v in ("correct", "partly_correct", "wrong")},
                "handScore": pct(measured["hand_score"]),
                "judgeScore": pct(measures.score(by_id[qid]["verdict"] for qid in ten)),
                "agreeing": measured["agreeing"],
                "compared": measured["compared"],
                "citationsHeld": sum(cites),
                "citationsChecked": len(cites),
                "periodRight": measured["period_right"],
                "periodChecked": measured["period_checked"],
                "differ": [
                    {"id": qid, "judge": judged, "hand": by_hand}
                    for qid, judged, by_hand in measured["differ"]
                ],
                "marks": {qid: marks[qid]["verdict"] for qid in ten},
            }
    answers = {}
    for r in rows:
        result = (records.get(r["id"]) or {}).get("result") or {}
        cited = set(result.get("citations") or [])
        answers[r["id"]] = {
            "verdict": r["verdict"],
            "judge": r["judge"],
            "refused": r["refused"],
            "refusal": r["refusal"],
            "recall5": pct(r["recall"]),
            "seconds": r["seconds"],
            "answer": clean(result.get("answer"), f"{folder.name} {r['id']}"),
            "sources": [
                {"n": s["n"], "document": s["document_id"], "site": s["site_key"], "url": s["url"]}
                for s in result.get("sources") or []
                if s["n"] in cited
            ],
        }
    return {
        "role": role,
        "folder": folder.name,
        "mode": config.get("mode", "rag"),
        "setting": config["setting"],
        "date": run["started_at"][:10],
        "commit": run.get("commit"),
        "answerPrompt": config["answer_prompt"],
        "judgePrompt": config["judge_prompt"],
        "model": config["llm_model"],
        "reranker": config.get("reranker"),
        "categories": categories,
        "multiHop": {
            "correct": sum(1 for r in multi if r["verdict"] == "correct"),
            "questions": len(multi),
            "citedExpected": sum(r["cited_expected"] for r in multi),
            "cited": sum(len(r["cited_documents"]) for r in multi),
        },
        "jobSeconds": seconds(job),
        "stepSeconds": seconds(steps),
        "rerankSeconds": {
            "mean": one(statistics.mean(rerank)) if rerank else None,
            "max": one(max(rerank)) if rerank else None,
        },
        "hand": hand,
        "answers": answers,
    }


def link_layer(questions: list[Any]) -> dict[str, Any]:
    retrieval = json.loads((LINK / "retrieval-30.json").read_text(encoding="utf-8"))
    recall = {
        side: pct(measures.mean(item["recall"] for item in items))
        for side, items in retrieval.items()
    }
    runs = {}
    for folder in sorted(p for p in LINK.iterdir() if p.is_dir()):
        run, records = load_run(folder)
        side = "on" if run["config"].get("graph_link_edges") else "off"
        rows = [r for r in question_rows(questions, records) if r["asked"]]
        runs[side] = {
            "folder": folder.name,
            "date": run["started_at"][:10],
            "answerPrompt": run["config"]["answer_prompt"],
            "verdicts": {r["id"]: r["verdict"] for r in rows},
            "seconds": seconds([r["seconds"] for r in rows if r["seconds"] is not None]),
        }
    answerable = sum(1 for item in retrieval["off"] if item["recall"] is not None)
    return {"recall5": recall, "answerable": answerable, "runs": runs}


def build() -> dict[str, Any]:
    header, questions = load(ROOT / "eval" / "questions.json")
    return {
        "about": "Written by scripts/results_data.py from eval/; do not edit by hand.",
        "questionsVersion": header.get("version"),
        "categories": list(CATEGORIES),
        "questions": [
            {"id": q.id, "category": q.category, "lang": q.lang, "question": q.question}
            for q in questions
        ],
        "runs": [run_data(role, RESULTS / folder, questions) for role, folder in RUNS],
        "linkLayer": link_layer(questions),
    }


def home(data: dict[str, Any]) -> dict[str, Any]:
    """RAG against the first graph run (the hand-checked one), as on the Home page."""
    runs = {run["role"]: run for run in data["runs"]}

    def side(role: str) -> dict[str, Any]:
        run = runs[role]
        return {
            "folder": run["folder"],
            "date": run["date"],
            "score": run["categories"]["all"]["score"],
            "multiHop": run["multiHop"],
            "seconds": run["categories"]["all"]["seconds"]["mean"],
        }

    return {"about": data["about"], "rag": side("rag"), "graph": side("graph1")}


def outputs() -> dict[Path, str]:
    data = build()
    return {OUT: text(data), OUT_HOME: text(home(data))}


def text(data: dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def main() -> int:
    wanted = outputs()
    if "--check" in sys.argv:
        stale = [
            path
            for path, content in wanted.items()
            if not path.exists() or path.read_text(encoding="utf-8") != content
        ]
        for path in stale:
            print(f"{path.relative_to(ROOT)} is out of date: run python scripts/results_data.py")
        if not stale:
            print("results data matches eval/")
        return 1 if stale else 0
    for path, content in wanted.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(ROOT)} ({len(content.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
