"""The `judge` job of the evaluation (P15, brief Part B).

The evaluation runner adds one `judge` job per answer to grade; the
answer worker runs it like an `answer` job, through the model interface
(CLAUDE.md: model calls only in queued pipeline jobs). The prompt is
`prompts/judge.v1.md`; its weakness (the judge is the model that
answered) is written there and in every report.
"""

from typing import Any

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import locked
from crawler.models.interface import Usage
from crawler.models.meter import write_call
from crawler.models.registry import language_model
from crawler.rag import prompts

ROLE = "judge"
PROMPT_VERSION = "judge.v1"
VERDICTS = ("correct", "partly_correct", "wrong")
MAX_TOKENS = 300

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": list(VERDICTS)},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "reason"],
}


class BadVerdict(ValueError):
    """The judge's JSON does not have the asked shape: the attempt failed."""


def parse_verdict(data: dict[str, Any] | None) -> tuple[str, str]:
    if not isinstance(data, dict):
        raise BadVerdict("the judge gave no JSON object")
    verdict, reason = data.get("verdict"), data.get("reason", "")
    if verdict not in VERDICTS or not isinstance(reason, str):
        raise BadVerdict(f"the judge gave an unknown verdict: {verdict!r}")
    return verdict, reason


def judge(settings: Settings, job_id: int, token: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Grade one answer. Returns the result to store on the job."""
    with session_scope() as session:
        locked(session, PIPELINE, job_id, token)
    llm = language_model(settings)
    prompt = prompts.load(settings.prompts_dir, PROMPT_VERSION)
    filled = prompt.fill(
        question=payload["question"], expected=payload["expected"], answer=payload["answer"]
    )
    completion = llm.complete(prompt.system, filled, schema=SCHEMA, max_tokens=MAX_TOKENS)
    verdict, reason = parse_verdict(completion.data)
    return {
        "verdict": verdict,
        "reason": reason,
        "model": llm.name,
        "prompt": PROMPT_VERSION,
        "_usage": completion.usage,
    }


def store(session: Any, job: m.PipelineJob, result: dict[str, Any]) -> str:
    """Keep the verdict (and its model call) on the job. Returns the outcome."""
    usage: Usage | None = result.pop("_usage", None)
    if usage is not None:
        write_call(session, role=ROLE, model=result["model"], items=1, usage=usage, job_id=job.id)
    job.result = result
    return result["verdict"]
