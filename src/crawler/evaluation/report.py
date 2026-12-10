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
from collections.abc import Callable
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
        # A cited source is an expected one by its document or by its property.
        properties = {item["document_id"]: item["property"] for item in result.get("ranking", [])}
        numbers = set(result.get("citations", []))
        cited = [s["document_id"] for s in result.get("sources", []) if s["n"] in numbers]
        expected_documents = {s.document_id for s in q.sources}
        cited_expected = sum(
            1
            for document in cited
            if document in expected_documents or properties.get(document) in q.expected_properties
        )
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
                "cited_documents": cited,
                "cited_expected": cited_expected,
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

# How many answers of each category Mariam checks. The picks follow a rule
# fixed before the run (the first questions of each category by id, English
# and Arabic in turn), so they are not the ten best; refusals are included.
HAND_QUOTA = {
    "single_fact": 3,
    "multi_source": 2,
    "multi_hop": 3,
    "listing": 1,
    "unanswerable": 1,
}
PASSAGE_LIMIT = 1500
VERDICT_LINE = re.compile(
    r"^Verdict:\s*\[(.)\]\s*correct\s*\[(.)\]\s*partly_correct\s*\[(.)\]\s*wrong", re.MULTILINE
)
PERIOD_LINE = re.compile(
    r"^Period:\s*\[(.)\]\s*right\s*\[(.)\]\s*wrong\s*\[(.)\]\s*no period", re.MULTILINE
)
CITATION_LINE = re.compile(
    r"^- \[(\d+)\] .*?holds it:\s*\[(.)\]\s*yes\s*\[(.)\]\s*no", re.MULTILINE
)
HEADING = re.compile(r"^### (\w+)\b.*$", re.MULTILINE)
PERIODS = ("right", "wrong", "none")


def _in_turn(group: list[Question]) -> list[Question]:
    """English and Arabic questions in turn, each language by id."""
    english = sorted((q for q in group if q.lang == "en"), key=lambda q: q.id)
    arabic = sorted((q for q in group if q.lang == "ar"), key=lambda q: q.id)
    out: list[Question] = []
    while english or arabic:
        if english:
            out.append(english.pop(0))
        if arabic:
            out.append(arabic.pop(0))
    return out


def hand_picks(questions: list[Question], records: dict[str, dict[str, Any]]) -> list[Question]:
    """The questions checked by hand: a quota per category, both languages.

    The rule does not look at the answers: a question that was asked is
    taken whether it was answered well, badly or refused.
    """
    picks: list[Question] = []
    for category in CATEGORIES:
        asked = [q for q in questions if q.category == category and records.get(q.id)]
        picks += _in_turn(asked)[: HAND_QUOTA.get(category, 0)]
    return picks


def _quote(text: str) -> list[str]:
    text = " ".join(text.split())
    if len(text) > PASSAGE_LIMIT:
        text = text[:PASSAGE_LIMIT].rstrip() + " … (cut; the link has the rest)"
    return [f"  > {text}"]


def hand_file(
    questions: list[Question],
    records: dict[str, dict[str, Any]],
    passages: dict[str, dict[int, str]] | None = None,
) -> str:
    """The file Mariam marks: one answer after the other, with its cited passages.

    `passages` gives, per question id, the text of each numbered source as
    the model was given it (read from the database; not kept in the run).
    """
    picks = hand_picks(questions, records)
    lines = [
        f"# Hand check of {len(picks)} answers",
        "",
        "For each answer put an `x` in one box per line:",
        "",
        "- **Verdict**: the same scale as the judge, whose verdict is not shown",
        "  here. For a refusal: correct if refusing was right.",
        "- **Period**: are the periods of the prices (per month, per year) as in",
        "  the cited listings? The figure check does not see a changed period.",
        "- **Cited sources**: does the quoted passage hold what the answer cites",
        "  it for?",
        "",
        "The passages are the text given to the model, as stored (contact",
        "details removed).",
        "",
    ]
    for q in picks:
        result = records[q.id].get("result") or {}
        sources = {s["n"]: s for s in result.get("sources", [])}
        texts = (passages or {}).get(q.id, {})
        refused = result.get("status") != "answered"
        answer = (
            f"(refused: {result.get('refusal') or records[q.id].get('state')})"
            if refused
            else result.get("answer")
        )
        lines += [
            f"### {q.id} ({CATEGORY_NAMES[q.category]}, {q.lang})",
            "",
            f"**Question:** {q.question}",
            "",
            f"**Expected:** {q.expected}",
            "",
        ]
        if q.note:
            lines += [f"*Note:* {q.note}", ""]
        lines += [
            f"**Answer:** {answer}",
            "",
            "Verdict: [ ] correct   [ ] partly_correct   [ ] wrong",
            "",
            "Period: [ ] right   [ ] wrong   [ ] no period in the answer",
            "",
        ]
        if not refused:
            lines += ["Cited sources:", ""]
            for n in result.get("citations", []):
                source = sources.get(n, {})
                lines.append(
                    f"- [{n}] document {source.get('document_id')} ({source.get('site_key')}) "
                    f"<{source.get('url')}> holds it: [ ] yes   [ ] no"
                )
                if texts.get(n):
                    lines += _quote(texts[n])
            lines.append("")
    return "\n".join(lines)


def _ticked(boxes: tuple[str, ...]) -> int | None:
    chosen = [index for index, box in enumerate(boxes) if box.strip().lower() == "x"]
    return chosen[0] if len(chosen) == 1 else None


def read_hand(text: str) -> dict[str, dict[str, Any]]:
    """id -> verdict, period ("right", "wrong", "none") and citations {n: bool}."""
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
        period = None
        found = PERIOD_LINE.search(part)
        if found:
            choice = _ticked(found.groups())
            period = None if choice is None else PERIODS[choice]
        citations = {}
        for line in CITATION_LINE.finditer(part):
            choice = _ticked((line.group(2), line.group(3)))
            if choice is not None:
                citations[int(line.group(1))] = choice == 0
        marks[heading.group(1)] = {"verdict": verdict, "period": period, "citations": citations}
    return marks


def hand_measures(rows: list[dict[str, Any]], marks: dict[str, dict[str, Any]]) -> dict[str, Any]:
    by_id = {row["id"]: row for row in rows}
    pairs = [
        (qid, by_id[qid]["judge"], mark["verdict"])
        for qid, mark in marks.items()
        if mark["verdict"] and qid in by_id and by_id[qid]["judge"]
    ]
    agreeing, compared = measures.agreement([(judged, by_hand) for _, judged, by_hand in pairs])
    cites = [held for mark in marks.values() for held in mark["citations"].values()]
    with_period = [
        mark["period"] for mark in marks.values() if mark.get("period") in ("right", "wrong")
    ]
    return {
        "checked": sum(1 for mark in marks.values() if mark["verdict"]),
        "agreeing": agreeing,
        "compared": compared,
        "differ": [pair for pair in pairs if pair[1] != pair[2]],
        "hand_score": measures.score(mark["verdict"] for mark in marks.values() if mark["verdict"]),
        "citation_precision": measures.citation_precision(cites),
        "citations_checked": len(cites),
        "period_right": sum(1 for period in with_period if period == "right"),
        "period_checked": len(with_period),
    }


# --- Where the measures disagree -------------------------------------------------


def disagreements(rows: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """(question id, what disagrees), so no case hides in an average."""
    out = []
    for r in rows:
        if not r["asked"]:
            continue
        if r["category"] == "unanswerable":
            if r["refused"] is False:
                out.append((r["id"], "unanswerable, but answered"))
            continue
        if r["refused"]:
            found = "in the top 5" if r["hit"] else "not in the top 5"
            out.append((r["id"], f"refused ({r['refusal']}); an expected listing was {found}"))
            continue
        good = r["judge"] in ("correct", "partly_correct")
        if good and not r["hit"]:
            out.append((r["id"], f"judge: {r['judge']}, but no expected listing in the top 5"))
        elif good and not r["cited_expected"]:
            cited = ", ".join(str(d) for d in r["cited_documents"]) or "none"
            out.append(
                (
                    r["id"],
                    f"judge: {r['judge']}, but no expected listing is cited "
                    f"(cited documents: {cited})",
                )
            )
        if r["judge"] == "wrong" and r["recall"] == 1.0:
            out.append((r["id"], "judge: wrong, though every expected listing is in the top 5"))
        if r["warnings"]:
            shown = ", ".join(str(w) for w in r["warnings"])
            out.append((r["id"], f"shown with a figure warning: {shown}"))
    return out


# --- The report file ------------------------------------------------------------


def load_run(folder: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    run = json.loads((folder / RUN).read_text(encoding="utf-8"))
    return run, Store(folder).load()


Passages = Callable[[list[Question], dict[str, dict[str, Any]]], dict[str, dict[int, str]]]


def run_report(
    folder: Path, questions: list[Question], passages: Passages | None = None
) -> tuple[str, dict[str, Any]]:
    """The Markdown report of one run and its numbers.

    The hand-check file is written once, when every question has been
    asked; `passages` reads the cited passages for it.
    """
    run, records = load_run(folder)
    rows = question_rows(questions, records)
    data = summary(rows)
    hand_path = folder / HAND
    if not hand_path.exists() and sum(1 for r in rows if r["asked"]) == len(questions):
        texts = passages(hand_picks(questions, records), records) if passages else None
        hand_path.write_text(hand_file(questions, records, texts), encoding="utf-8", newline="\n")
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
            f"{_pct(hand['citation_precision'])} over {hand['citations_checked']} citations; "
            f"period right in {hand['period_right']} of {hand['period_checked']} answers "
            "that state one.",
            "",
        ]
        if hand["differ"]:
            lines += ["Judge and hand check differ on:", ""]
            lines += [
                f"- {qid}: judge {judged}, hand {by_hand}"
                for qid, judged, by_hand in hand["differ"]
            ]
            lines.append("")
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
    cases = disagreements(rows)
    lines += ["", "## Where the measures disagree", ""]
    lines += [f"- **{qid}**: {what}" for qid, what in cases] or ["None."]
    text = "\n".join(lines) + "\n"
    numbers = {"run": folder.name, "rows": rows, "hand": hand, "disagreements": cases}
    return text, {**numbers, "summary": data}


BASELINE = ("multi_hop", "listing")


def baseline(runs: list[tuple[str, list[dict[str, Any]]]]) -> str:
    """Multi-hop and listing questions one by one: what the graph mode must beat (P18)."""
    names = [name for name, _ in runs]
    head = "| Question | Category | " + " | ".join(
        f"{n}: Recall@5 | {n}: judge | {n}: s" for n in names
    )
    lines = [head + " |", "|" + "---|" * (2 + 3 * len(names))]
    for index, first in enumerate(runs[0][1]):
        if first["category"] not in BASELINE:
            continue
        cells = [first["id"], CATEGORY_NAMES[first["category"]]]
        for _, rows in runs:
            r = rows[index]
            verdict = f"refused ({r['refusal']})" if r["refused"] else (r["judge"] or "–")
            seconds = "–" if r["seconds"] is None else f"{r['seconds']:.1f}"
            cells += [_pct(r["recall"]), verdict, seconds]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run_name(config: dict[str, Any]) -> str:
    """A run's name in a comparison: its setting, and what sets it apart."""
    name = str(config["setting"])
    if config.get("mode") == "graph":
        return f"graph ({name})"
    return f"{name} + place names" if config.get("rag_place_names") else name


def compare(folders: list[Path], questions: list[Question]) -> str:
    """The settings side by side, the P18 baseline, and each run's disagreements."""
    summaries, all_rows = [], []
    for folder in folders:
        run, records = load_run(folder)
        rows = question_rows(questions, records)
        summaries.append((run_name(run["config"]), summary(rows)))
        all_rows.append((run_name(run["config"]), rows))
    parts = [
        table(summaries),
        "",
        "Multi-hop and listing questions, one by one (the baseline for the graph mode):",
        "",
        baseline(all_rows),
    ]
    for name, rows in all_rows:
        cases = disagreements(rows)
        parts += ["", f"Where the measures disagree, `{name}`:", ""]
        parts += [f"- **{qid}**: {what}" for qid, what in cases] or ["None."]
    return "\n".join(parts) + "\n"
