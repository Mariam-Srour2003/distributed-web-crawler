"""The report of one or more evaluation runs (P15, brief Part B).

Per run: a table per category (Hit@5, Recall@5, correctness by the
judge, refusals on both sides, seconds), the agreement of the judge with
Mariam's hand check and the citation precision of the hand-checked
answers. With two runs (the `large` and `small` chunking settings), one
table side by side.
"""

import json
import re
import statistics
from pathlib import Path
from typing import Any

from crawler.evaluation import measures
from crawler.evaluation.questions import CATEGORIES, CATEGORY_NAMES, Question
from crawler.evaluation.runner import RUN, Store

HAND = "hand-check.md"
HAND_COUNT = 10
JUDGE_WEAKNESS = (
    "The judge is the model that wrote the answers (judge.v1 on the same "
    "language model): it is likely to be too kind to them. Its agreement "
    "with the hand check is the measure of how far to trust it."
)


def _pct(value: float | None) -> str:
    return "–" if value is None else f"{value * 100:.0f}%"


def _secs(values: list[float]) -> str:
    if not values:
        return "–"
    return f"{statistics.mean(values):.1f} / {statistics.median(values):.1f}"


def question_rows(
    questions: list[Question], records: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    """One row per question with every measure of it."""
    rows = []
    for q in questions:
        record = records.get(q.id) or {}
        result = record.get("result") or {}
        refused = result.get("status") == "refused" or record.get("state") == "dead"
        ranking = [item["property"] for item in result.get("ranking", [])]
        judged = (record.get("judge") or {}).get("verdict")
        measured = bool(record) and not q.refuse
        rows.append(
            {
                "id": q.id,
                "category": q.category,
                "lang": q.lang,
                "asked": bool(record),
                "state": record.get("state"),
                "refused": refused if record else None,
                "refusal": result.get("refusal"),
                "recall": measures.recall_at(q.expected_properties, ranking) if measured else None,
                "hit": measures.hit_at(q.expected_properties, ranking) if measured else None,
                "verdict": measures.verdict_for(q.refuse, refused, judged) if record else None,
                "judge": judged,
                "seconds": record.get("end_to_end_seconds"),
                "warnings": result.get("figure_warnings") or [],
            }
        )
    return rows


def summary(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Measures per category and for all questions."""
    groups = {category: [r for r in rows if r["category"] == category] for category in CATEGORIES}
    groups["all"] = rows
    out = {}
    for name, group in groups.items():
        asked = [r for r in group if r["asked"]]
        should_refuse = {r["id"] for r in group if r["category"] == "unanswerable"}
        refusals = measures.refusals((r["id"] in should_refuse, r["refused"]) for r in asked)
        out[name] = {
            "questions": len(group),
            "asked": len(asked),
            "hit5": measures.mean(None if r["hit"] is None else float(r["hit"]) for r in asked),
            "recall5": measures.mean(r["recall"] for r in asked),
            "correct": measures.score(r["verdict"] for r in asked),
            "judged": sum(1 for r in asked if r["verdict"] is not None),
            "refusals": refusals,
            "seconds": [r["seconds"] for r in asked if r["seconds"] is not None],
        }
    return out


def table(runs: list[tuple[str, dict[str, dict[str, Any]]]]) -> str:
    """The per-category table; several runs side by side."""
    names = [name for name, _ in runs]
    head = "| Category | n | " + " | ".join(
        f"{n}: Hit@5 | {n}: Recall@5 | {n}: correct | {n}: refusals | {n}: s mean/median"
        for n in names
    )
    lines = [head + " |", "|" + "---|" * (2 + 5 * len(names))]
    for category in (*CATEGORIES, "all"):
        first = runs[0][1][category]
        cells = [CATEGORY_NAMES.get(category, "**All**"), str(first["questions"])]
        for _, data in runs:
            row = data[category]
            ref = row["refusals"]
            refusal_cell = (
                f"{ref.refused_right}/{ref.should_refuse} refused"
                if category == "unanswerable"
                else f"{ref.refused_wrongly}/{ref.should_answer} wrongly refused"
            )
            if category == "all":
                refusal_cell = (
                    f"{ref.refused_right}/{ref.should_refuse} right, "
                    f"{ref.refused_wrongly}/{ref.should_answer} wrong"
                )
            cells += [
                _pct(row["hit5"]),
                _pct(row["recall5"]),
                f"{_pct(row['correct'])} ({row['judged']})",
                refusal_cell,
                _secs(row["seconds"]),
            ]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


# --- The hand check of ten answers --------------------------------------------

VERDICT_LINE = re.compile(
    r"^Verdict:\s*\[(.)\]\s*correct\s*\[(.)\]\s*partly_correct\s*\[(.)\]\s*wrong", re.MULTILINE
)
CITATION_LINE = re.compile(
    r"^- \[(\d+)\] .*?holds it:\s*\[(.)\]\s*yes\s*\[(.)\]\s*no", re.MULTILINE
)
HEADING = re.compile(r"^### (\w+)\s*$", re.MULTILINE)


def hand_picks(questions: list[Question], records: dict[str, dict[str, Any]]) -> list[Question]:
    """Ten answered questions, taken in turn from each answerable category."""
    answered = {
        q.id
        for q in questions
        if not q.refuse
        and ((records.get(q.id) or {}).get("result") or {}).get("status") == "answered"
    }
    queues = [[q for q in questions if q.category == c and q.id in answered] for c in CATEGORIES]
    picks: list[Question] = []
    while len(picks) < HAND_COUNT and any(queues):
        for queue in queues:
            if queue and len(picks) < HAND_COUNT:
                picks.append(queue.pop(0))
    return picks


def hand_file(questions: list[Question], records: dict[str, dict[str, Any]]) -> str:
    lines = [
        "# Hand check of ten answers",
        "",
        "For each answer: the verdict (same scale as the judge, whose verdict is",
        "not shown here), and for each cited source whether it holds the",
        "statement it is cited for. Put an `x` in one box per line.",
        "",
    ]
    for q in hand_picks(questions, records):
        result = records[q.id]["result"]
        sources = {s["n"]: s for s in result.get("sources", [])}
        lines += [
            f"### {q.id}",
            "",
            f"**Question:** {q.question}",
            "",
            f"**Expected:** {q.expected}",
            "",
            f"**Answer:** {result.get('answer')}",
            "",
            "Verdict: [ ] correct   [ ] partly_correct   [ ] wrong",
            "",
            "Cited sources:",
            "",
        ]
        for n in result.get("citations", []):
            source = sources.get(n, {})
            lines.append(
                f"- [{n}] document {source.get('document_id')} ({source.get('site_key')}) "
                f"<{source.get('url')}> holds it: [ ] yes   [ ] no"
            )
        lines.append("")
    return "\n".join(lines)


def _ticked(boxes: tuple[str, ...]) -> int | None:
    chosen = [index for index, box in enumerate(boxes) if box.strip().lower() == "x"]
    return chosen[0] if len(chosen) == 1 else None


def read_hand(text: str) -> dict[str, dict[str, Any]]:
    """id -> {"verdict": str | None, "citations": {n: bool}} from a marked file."""
    marks: dict[str, dict[str, Any]] = {}
    headings = list(HEADING.finditer(text))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        part = text[heading.end() : end]
        verdict = None
        found = VERDICT_LINE.search(part)
        if found:
            choice = _ticked(found.groups())
            verdict = None if choice is None else measures.SCORES_ORDER[choice]
        citations = {}
        for line in CITATION_LINE.finditer(part):
            choice = _ticked((line.group(2), line.group(3)))
            if choice is not None:
                citations[int(line.group(1))] = choice == 0
        marks[heading.group(1)] = {"verdict": verdict, "citations": citations}
    return marks


def hand_measures(rows: list[dict[str, Any]], marks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by_id = {row["id"]: row for row in rows}
    pairs = [
        (by_id[qid]["judge"], mark["verdict"])
        for qid, mark in marks.items()
        if mark["verdict"] and qid in by_id and by_id[qid]["judge"]
    ]
    agreeing, compared = measures.agreement(pairs)
    cites = [held for mark in marks.values() for held in mark["citations"].values()]
    return {
        "checked": sum(1 for mark in marks.values() if mark["verdict"]),
        "agreeing": agreeing,
        "compared": compared,
        "hand_score": measures.score(mark["verdict"] for mark in marks.values() if mark["verdict"]),
        "citation_precision": measures.citation_precision(cites),
        "citations_checked": len(cites),
    }


# --- The report file ------------------------------------------------------------


def load_run(folder: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    run = json.loads((folder / RUN).read_text(encoding="utf-8"))
    return run, Store(folder).load()


def run_report(folder: Path, questions: list[Question]) -> tuple[str, dict[str, Any]]:
    """The Markdown report of one run and its numbers."""
    run, records = load_run(folder)
    rows = question_rows(questions, records)
    data = summary(rows)
    hand_path = folder / HAND
    if not hand_path.exists() and sum(1 for r in rows if r["asked"]) == len(questions):
        hand_path.write_text(hand_file(questions, records), encoding="utf-8")
    hand = (
        hand_measures(rows, read_hand(hand_path.read_text(encoding="utf-8")))
        if (hand_path.exists())
        else None
    )
    config = run["config"]
    lines = [
        f"# Evaluation run `{folder.name}`",
        "",
        f"- Setting: `{config['setting']}`; models: `{config['llm_model']}` "
        f"({config['llm_provider']}), embeddings `{config['embedding_model']}` "
        f"({config['embedding_provider']}), context {config['llm_context_tokens']} tokens",
        f"- Prompts: `{config['answer_prompt']}`, judge `{config['judge_prompt']}`",
        f"- Commit: `{run.get('commit')}`; questions `{run.get('questions_file')}` "
        f"(sha256 {run.get('questions_sha256')})",
        f"- Questions asked: {data['all']['asked']} of {data['all']['questions']}",
        "",
        table([(config["setting"], data)]),
        "",
        "Hit@5: an expected listing in the top 5 retrieved (the brief's measure). "
        "Recall@5: the share of the expected listings there. Correct: the judge's "
        "score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal "
        "of an answerable question counts as wrong. Seconds: from the question to "
        "the stored answer, mean / median.",
        "",
        f"**The judge's weakness.** {JUDGE_WEAKNESS}",
        "",
    ]
    if hand and hand["checked"]:
        lines += [
            f"**Hand check** ({hand['checked']} answers): judge agrees on "
            f"{hand['agreeing']} of {hand['compared']}; hand score "
            f"{_pct(hand['hand_score'])}; citation precision "
            f"{_pct(hand['citation_precision'])} over {hand['citations_checked']} citations.",
            "",
        ]
    else:
        lines += ["**Hand check:** not done yet (`hand-check.md`).", ""]
    lines += [
        "| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} | {r['lang']} | {r['state'] or '–'} | "
            f"{r['refusal'] or {True: 'yes', False: 'no', None: '–'}[r['refused']]} | "
            f"{'–' if r['hit'] is None else ('yes' if r['hit'] else 'no')} | "
            f"{_pct(r['recall'])} | {r['verdict'] or '–'} | {r['judge'] or '–'} | "
            f"{r['seconds'] if r['seconds'] is not None else '–'} |"
        )
    text = "\n".join(lines) + "\n"
    numbers = {"run": folder.name, "rows": rows, "hand": hand}
    return text, {**numbers, "summary": data}


def compare(folders: list[Path], questions: list[Question]) -> str:
    runs = []
    for folder in folders:
        run, records = load_run(folder)
        runs.append((run["config"]["setting"], summary(question_rows(questions, records))))
    return table(runs) + "\n"
