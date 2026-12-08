"""The outbox: a new document version asks to be indexed (decision D-089).

`enqueue_index` is called inside the transaction that stores the
version, so the job exists if and only if the version does. Nothing is
sent to the broker here: the scheduler publishes `pending` jobs, as it
does for crawl tasks, and the sweeper republishes a job whose message
was lost. No model is called here; the crawler stays LLM-free.
"""

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import Site

INDEX = "index"
EMBED = "embed"
QUERY = "query"  # the vector of a search text (P14)
ANSWER = "answer"  # a cited answer to a question (P14)
JUDGE = "judge"  # the grade of an evaluation answer (P15)
EXTRACT = "extract"  # the facts of one chunk, for the graph (P16)


def is_indexed(site: Site, settings: Settings | None = None) -> bool:
    if site.index is None:
        return False
    if site.test:
        return (settings or get_settings()).index_test_sites
    return True


def enqueue_index(
    session: Session, document_id: int, version_id: int, *, generation: int = 0
) -> int | None:
    """Add the `index` job of one version; None if it is already there."""
    return session.execute(
        insert(m.PipelineJob)
        .values(
            kind=INDEX,
            document_id=document_id,
            version_id=version_id,
            setting="",
            generation=generation,
        )
        .on_conflict_do_nothing(constraint="uq_pipeline_jobs_once")
        .returning(m.PipelineJob.id)
    ).scalar_one_or_none()
