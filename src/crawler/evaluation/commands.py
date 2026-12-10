"""What `crawler eval prepare | run | report` do (P15)."""

import sys
from pathlib import Path
from typing import Any

from sqlalchemy import select

from crawler.core import models as m
from crawler.core.contacts import remove_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.evaluation import questions as qs
from crawler.evaluation import report, runner

QUESTIONS = "questions.json"
CHECK = "check-questions.md"
RESULTS = "results"


def cited_passages(
    picks: list[qs.Question], records: dict[str, dict[str, Any]]
) -> dict[str, dict[int, str]]:
    """question id -> source number -> the chunk given to the model, for the hand check.

    A run keeps no listing text, so the text is read here: the answer
    job's sources name their chunks. Contact details are removed again.
    """
    out: dict[str, dict[int, str]] = {}
    with session_scope() as session:
        for q in picks:
            record = records.get(q.id) or {}
            job_id = record.get("job_id")
            job = session.get(m.PipelineJob, job_id) if job_id else None
            sources = ((job.result if job else None) or {}).get("sources", [])
            cited = set((record.get("result") or {}).get("citations") or [])
            chunks = {s["n"]: s["chunk_id"] for s in sources if s["n"] in cited}
            rows = session.execute(
                select(m.Chunk.id, m.Chunk.text).where(m.Chunk.id.in_(chunks.values()))
            ).all()
            texts = {row.id: row.text for row in rows}
            out[q.id] = {
                n: remove_contacts(texts[chunk])[0] for n, chunk in chunks.items() if chunk in texts
            }
    return out


def prepare(folder: Path, *, force: bool = False) -> dict:
    """Check every passage in the database, fill urls and properties, write the check file."""
    path = folder / QUESTIONS
    header, questions = qs.load(path)
    with session_scope() as session:
        missing = qs.prepare(session, questions)
    qs.save(path, header, questions)
    check = folder / CHECK
    marked = check.exists() and any(qs.read_marks(check.read_text(encoding="utf-8")).values())
    if marked and not force:
        written = f"{CHECK} already holds marks: not written again (use --force)"
    else:
        check.write_text(qs.check_file(questions), encoding="utf-8", newline="\n")
        written = CHECK
    return {"questions": len(questions), "passages_not_found": missing, "check_file": written}


def run(
    folder: Path,
    *,
    setting: str,
    only: list[str] | None,
    api_url: str,
    commit: str,
    judge: bool = True,
    mode: str = "rag",
) -> dict:
    settings = get_settings()
    path = folder / QUESTIONS
    _, questions = qs.load(path)
    if only:
        unknown = set(only) - {q.id for q in questions}
        if unknown:
            raise ValueError(f"unknown question ids: {sorted(unknown)}")
        questions = [q for q in questions if q.id in only]
    config = runner.run_config(settings, setting, mode)
    name = setting if mode == "rag" else f"{mode}-{setting}"
    out = folder / RESULTS / f"{name}-{runner.run_key(config)}"
    store = runner.Store(out)
    runner.write_run_file(out, config, commit=commit, questions=path)
    api = runner.HttpApi(api_url, settings.admin_username, settings.admin_password, mode=mode)
    judges = runner.DatabaseJudges() if judge else None
    log = lambda line: print(line, file=sys.stderr, flush=True)  # noqa: E731
    records = runner.Runner(api=api, judges=judges, store=store, setting=setting, log=log).run(
        questions
    )
    runner.write_run_file(out, config, commit=commit, questions=path)
    _, all_questions = qs.load(path)
    text, _ = report.run_report(out, all_questions, cited_passages)
    (out / "report.md").write_text(text, encoding="utf-8", newline="\n")
    return {"run": str(out), "asked": len(records), "report": str(out / "report.md")}


def write_reports(folder: Path, runs: list[Path]) -> str:
    _, questions = qs.load(folder / QUESTIONS)
    for run_folder in runs:
        text, _ = report.run_report(run_folder, questions, cited_passages)
        (run_folder / "report.md").write_text(text, encoding="utf-8", newline="\n")
    return report.compare(runs, questions)
