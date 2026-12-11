"""The evaluation runner (P15, brief Part B).

It asks every question through the API (`POST /ask`, then `GET
/ask/{id}`): the same `answer` jobs as the Ask page, not a side path.
Then it adds one `judge` job per answer to grade, which the answer
worker runs with the judge prompt.

A run is the set of answers made with the same models, prompts and
settings: its key is a hash of them, and its folder is
`eval/results/<setting>-<key>/`. Every step is appended to
`answers.jsonl` as soon as it is known (the job id when a question is
asked, the result when it is done), so a run that stops can be started
again: a question already answered with the same text is not asked
again, and a job that was asked but not finished is waited for, not
asked twice.

Nothing with contact details is stored: the answers have been through
the contact scan already (D-096); the runner scans them again, and keeps
no listing text, only document ids, sites and links.
"""

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import httpx

from crawler.core import models as m
from crawler.core.contacts import remove_contacts
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.evaluation import judge
from crawler.evaluation.questions import Question
from crawler.pipeline.outbox import JUDGE
from crawler.rag import answer, graph_answer

FINAL = ("done", "dead")
ANSWERS = "answers.jsonl"
RUN = "run.json"


def run_config(settings: Settings, setting: str, mode: str = "rag") -> dict[str, Any]:
    """What decides the answers of a run; its hash is the run's key.

    Mode `rag` with the place names switched off adds nothing, so the
    key of a run made before P16 can still be computed
    (`RAG_PLACE_NAMES=false`); with them on, the key is a new one.
    """
    if mode == "graph":
        # The link layer (P17) is part of the key only when it is on.
        links = {"graph_link_edges": True} if settings.graph_link_edges else {}
        return {
            **run_config(settings, setting),
            **links,
            "mode": "graph",
            "answer_prompt": graph_answer.PROMPT_VERSION,
        }
    names = {"rag_place_names": True} if settings.rag_place_names else {}
    # The re-ranker (P17) is part of the key only when it is on, so that
    # the key of every earlier run can still be computed.
    reranking = (
        {
            "reranker": f"{settings.reranker_provider}:{settings.reranker_model}",
            "rerank_candidates": settings.rerank_candidates,
        }
        if settings.reranker_provider != "none"
        else {}
    )
    return {
        **names,
        **reranking,
        "setting": setting,
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
        "llm_context_tokens": settings.llm_context_tokens,
        "embedding_provider": settings.embedding_provider,
        "embedding_model": settings.embedding_model,
        "answer_prompt": answer.PROMPT_VERSION,
        "judge_prompt": judge.PROMPT_VERSION,
        "rag_max_distance": settings.rag_max_distance,
        "rag_context_chunks": settings.rag_context_chunks,
        "rag_candidates": settings.rag_candidates,
        "rrf_k": settings.rrf_k,
    }


def run_key(config: dict[str, Any]) -> str:
    text = json.dumps(config, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]


class Api(Protocol):
    def ask(self, question: str, setting: str) -> int: ...
    def job(self, job_id: int) -> dict[str, Any]: ...


class HttpApi:
    """The API as the UI uses it, signed in as the admin of the settings."""

    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        *,
        site: str | None = None,
        timeout: float = 30,
        mode: str = "rag",
    ) -> None:
        self.mode = mode
        # One site only for the scenario tests; the evaluation asks all real sites.
        self.site = site
        response = httpx.post(
            f"{base_url}/auth/login",
            json={"username": username, "password": password},
            timeout=timeout,
        )
        response.raise_for_status()
        token = response.json()["access_token"]
        self.client = httpx.Client(
            base_url=base_url, headers={"Authorization": f"Bearer {token}"}, timeout=timeout
        )

    def ask(self, question: str, setting: str) -> int:
        body = {"question": question, "setting": setting}
        if self.site:
            body["site"] = self.site
        if self.mode != "rag":
            body["mode"] = self.mode
        response = self.client.post("/ask", json=body)
        response.raise_for_status()
        return int(response.json()["id"])

    def job(self, job_id: int) -> dict[str, Any]:
        response = self.client.get(f"/ask/{job_id}")
        response.raise_for_status()
        return response.json()


class Judges(Protocol):
    def add(self, payload: dict[str, Any]) -> int: ...
    def job(self, job_id: int) -> dict[str, Any]: ...


class DatabaseJudges:
    """`judge` jobs, added to the pipeline like the CLI adds index jobs."""

    def add(self, payload: dict[str, Any]) -> int:
        with session_scope() as session:
            job = m.PipelineJob(kind=JUDGE, setting="", payload=payload, requested_by="eval")
            session.add(job)
            session.flush()
            return job.id

    def job(self, job_id: int) -> dict[str, Any]:
        with session_scope() as session:
            job = session.get(m.PipelineJob, job_id)
            if job is None:
                raise LookupError(f"judge job {job_id} is not in the database")
            return {
                "id": job.id,
                "state": job.state,
                "result": job.result,
                "last_error": job.last_error,
            }


class Store:
    """`answers.jsonl` of one run: the last line of a question wins."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.path = folder / ANSWERS
        folder.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, dict[str, Any]]:
        records: dict[str, dict[str, Any]] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    record = json.loads(line)
                    records[record["id"]] = record
        return records

    def append(self, record: dict[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")


def _clean(text: str | None) -> str | None:
    return remove_contacts(text)[0] if text else text


def slim(result: dict[str, Any] | None) -> dict[str, Any] | None:
    """What a run keeps of an answer: no listing text, no contact details."""
    if result is None:
        return None
    retrieval = result.get("retrieval") or {}
    retry = result.get("retry")
    return {
        "status": result.get("status"),
        "refusal": result.get("refusal"),
        "answer": _clean(result.get("answer")),
        "citations": result.get("citations", []),
        "sources": [
            {key: source.get(key) for key in ("n", "document_id", "site_key", "url")}
            for source in result.get("sources", [])
        ],
        "ranking": retrieval.get("ranking", []),
        "best_distance": retrieval.get("best_distance"),
        "figure_warnings": [w.get("figure") for w in result.get("figure_warnings", [])],
        "contacts_removed": result.get("contacts_removed"),
        "retry_problems": retry.get("problems") if retry else None,
        "model": result.get("model"),
        "prompt": result.get("prompt"),
        "setting": result.get("setting"),
        "model_calls": result.get("model_calls"),
        "seconds": result.get("seconds"),
        "usage": result.get("usage"),
    }


def _end_to_end(job: dict[str, Any]) -> float | None:
    try:
        created = datetime.fromisoformat(job["created_at"])
        changed = datetime.fromisoformat(job["state_changed_at"])
    except (KeyError, TypeError, ValueError):
        return None
    return round((changed - created).total_seconds(), 3)


@dataclass
class Runner:
    api: Api
    judges: Judges | None
    store: Store
    setting: str
    poll_seconds: float = 1.0
    timeout_seconds: float = 900.0
    log: Callable[[str], None] = print
    sleep: Callable[[float], None] = time.sleep

    def _wait(self, read: Callable[[int], dict[str, Any]], job_id: int) -> dict[str, Any]:
        deadline = time.monotonic() + self.timeout_seconds
        while True:
            job = read(job_id)
            if job["state"] in FINAL:
                return job
            if time.monotonic() > deadline:
                raise TimeoutError(f"job {job_id} did not end within {self.timeout_seconds} s")
            self.sleep(self.poll_seconds)

    def answer(self, question: Question, records: dict[str, dict[str, Any]]) -> dict[str, Any]:
        record = records.get(question.id)
        same = record is not None and record.get("hash") == question.text_hash
        if same and record["state"] in FINAL:
            self.log(f"{question.id}: kept from the earlier run (job {record['job_id']})")
            return record
        if same and record.get("job_id"):
            job_id = record["job_id"]
            self.log(f"{question.id}: waiting for job {job_id}, asked in the earlier run")
        else:
            job_id = self.api.ask(question.question, self.setting)
            self.store.append(
                {"id": question.id, "hash": question.text_hash, "job_id": job_id, "state": "asked"}
            )
            self.log(f"{question.id}: asked, job {job_id}")
        job = self._wait(self.api.job, job_id)
        done = {
            "id": question.id,
            "hash": question.text_hash,
            "job_id": job_id,
            "state": job["state"],
            "end_to_end_seconds": _end_to_end(job),
            "job_seconds": job.get("seconds"),
            "last_error": job.get("last_error"),
            "result": slim(job.get("result")),
            "judge": None,
        }
        self.store.append(done)
        result = done["result"] or {}
        self.log(
            f"{question.id}: {job['state']}, {result.get('status')}"
            f"{'/' + result['refusal'] if result.get('refusal') else ''},"
            f" {done['end_to_end_seconds']} s"
        )
        return done

    def grade(self, question: Question, record: dict[str, Any]) -> dict[str, Any]:
        """Ask the judge about an answer of an answerable question."""
        result = record.get("result") or {}
        if question.refuse or result.get("status") != "answered" or self.judges is None:
            return record
        known = record.get("judge") or {}
        if known.get("prompt") == judge.PROMPT_VERSION and known.get("state") in FINAL:
            return record
        job_id = known.get("job_id") if known.get("prompt") == judge.PROMPT_VERSION else None
        if job_id is None:
            job_id = self.judges.add(
                {
                    "question": question.question,
                    "expected": question.expected,
                    "answer": result.get("answer") or "",
                }
            )
            record = {
                **record,
                "judge": {"job_id": job_id, "prompt": judge.PROMPT_VERSION, "state": "asked"},
            }
            self.store.append(record)
        job = self._wait(self.judges.job, job_id)
        verdict = (job.get("result") or {}).get("verdict")
        record = {
            **record,
            "judge": {
                "job_id": job_id,
                "prompt": judge.PROMPT_VERSION,
                "state": job["state"],
                "verdict": verdict,
                "reason": (job.get("result") or {}).get("reason"),
                "model": (job.get("result") or {}).get("model"),
            },
        }
        self.store.append(record)
        self.log(f"{question.id}: judged {verdict}")
        return record

    def run(self, questions: list[Question]) -> dict[str, dict[str, Any]]:
        records = self.store.load()
        for question in questions:
            records[question.id] = self.answer(question, records)
        for question in questions:
            records[question.id] = self.grade(question, records[question.id])
        return records


def write_run_file(folder: Path, config: dict[str, Any], *, commit: str, questions: Path) -> None:
    """`run.json`: what made the run, kept with its answers."""
    path = folder / RUN
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data.update(
        {
            "key": run_key(config),
            "config": config,
            "commit": commit,
            "questions_file": questions.name,
            "questions_sha256": hashlib.sha256(questions.read_bytes()).hexdigest()[:16],
            "started_at": data.get("started_at") or datetime.now(UTC).isoformat(timespec="seconds"),
            "updated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
    )
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
