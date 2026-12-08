"""Dead letters: jobs that failed for good, and their retry. Admin only."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query

from crawler.api import schemas
from crawler.api.routers.deps import CONFLICT, FORBIDDEN, NOT_FOUND, Admin, Limit, http_error
from crawler.core import crawls

router = APIRouter(prefix="/dlq", tags=["dead letters"], responses=FORBIDDEN)


@router.get("", response_model=list[schemas.DeadLetterInfo])
def list_dead_letters(
    _: Admin,
    site: str | None = None,
    crawl_id: int | None = None,
    state: Annotated[Literal["open", "retried", "all"], Query(alias="status")] = "open",
    limit: Limit = 50,
) -> list[dict]:
    """Jobs that failed for good, newest first. Admin only."""
    return crawls.list_dead_letters(
        crawl_id,
        site_key=site,
        status=None if state == "all" else state,
        limit=limit,
        newest_first=True,
    )


@router.post(
    "/{dead_letter_id}/retry", response_model=schemas.Retried, responses={**NOT_FOUND, **CONFLICT}
)
def retry_dead_letter(dead_letter_id: int, identity: Admin) -> schemas.Retried:
    """Give a failed job another chance. Admin only.

    The job goes back to the queue with its attempts counted from zero.
    409 if it was already retried.
    """
    try:
        task_id = crawls.retry_dead_letter(dead_letter_id, by=identity.username)
    except crawls.CrawlError as error:
        raise http_error(error) from error
    return schemas.Retried(task_id=task_id)
