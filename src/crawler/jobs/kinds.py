"""The kinds of jobs the lifecycle knows: crawl tasks and pipeline jobs."""

from typing import Any

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.jobs.lifecycle import JobKind


def _crawl_dead_letter(session: Session, task: Any, reason: str) -> None:
    session.execute(
        insert(m.DeadLetter)
        .values(
            task_id=task.id,
            death_no=task.times_dead,
            crawl_id=task.crawl_id,
            url=task.url,
            last_error=reason,
            attempts=task.attempts,
            unfinished_deliveries=task.unfinished_deliveries,
        )
        .on_conflict_do_nothing(constraint="uq_dead_letters_task_death")
    )


CRAWL = JobKind(
    name="crawl",
    model=m.CrawlTask,
    claim_columns=(
        "id",
        "crawl_id",
        "site_key",
        "url",
        "url_hash",
        "kind",
        "depth",
        "carried",
        "attempts",
        "unfinished_deliveries",
    ),
    write_dead_letter=_crawl_dead_letter,
)

KINDS: dict[str, JobKind] = {CRAWL.name: CRAWL}


def _pipeline_dead_letter(session: Session, job: Any, reason: str) -> None:
    session.execute(
        insert(m.PipelineDeadLetter)
        .values(
            job_id=job.id,
            death_no=job.times_dead,
            kind=job.kind,
            document_id=job.document_id,
            version_id=job.version_id,
            setting=job.setting,
            last_error=reason,
            attempts=job.attempts,
            unfinished_deliveries=job.unfinished_deliveries,
        )
        .on_conflict_do_nothing(constraint="uq_pipeline_dead_letters_job_death")
    )


# The model jobs of the Phase 2 pipeline (decision D-080): same lifecycle,
# their own table and dead-letter list.
PIPELINE = JobKind(
    name="pipeline",
    model=m.PipelineJob,
    claim_columns=(
        "id",
        "kind",
        "document_id",
        "version_id",
        "setting",
        "generation",
        "attempts",
        "unfinished_deliveries",
    ),
    write_dead_letter=_pipeline_dead_letter,
)

KINDS[PIPELINE.name] = PIPELINE
