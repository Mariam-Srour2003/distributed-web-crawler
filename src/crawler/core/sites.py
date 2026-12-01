"""The site configuration file.

All knowledge about a website lives here, not in code: where the crawl
starts, how fast it may go, and which links it follows from which kind
of page (architecture, section 8.6). The extraction rules are added
with the storage phase.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

QUEUE_PREFIX = "site."

PageKind = Literal["list", "listing"]


class FollowRule(BaseModel):
    """Links matched by `selector` become tasks of kind `to`."""

    model_config = ConfigDict(extra="forbid")

    selector: str = Field(min_length=1)
    to: PageKind


class Rate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pages_per_second: float = Field(gt=0)


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_pages: int = Field(gt=0)


class Site(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    fetcher: Literal["http", "browser"]
    allowed_hosts: list[str] = Field(min_length=1)

    # Everything below is needed to crawl. A site without start URLs is
    # known to the system but cannot be crawled yet.
    start_urls: list[str] = Field(default_factory=list)
    rate: Rate = Rate(pages_per_second=0.33)
    limits: Limits = Limits(max_pages=1000)
    timeout_seconds: float = Field(default=10.0, gt=0)
    keep_query_params: list[str] | None = None
    # Links are followed from list pages only, through these rules.
    # Links on listing pages are never followed.
    follow: list[FollowRule] = Field(default_factory=list)


class SitesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sites: dict[str, Site] = Field(min_length=1)

    @field_validator("sites")
    @classmethod
    def keys_are_simple(cls, sites: dict[str, Site]) -> dict[str, Site]:
        for key in sites:
            if not key.replace("_", "").isalnum() or key != key.lower():
                raise ValueError(f"site key {key!r} must be lower-case letters, digits or '_'")
        return sites

    @property
    def queue_names(self) -> list[str]:
        """One queue per site, so a slow site cannot hold up the others."""
        return [queue_name(key) for key in sorted(self.sites)]


def queue_name(site_key: str) -> str:
    return f"{QUEUE_PREFIX}{site_key}"


def load_sites(path: str | Path) -> SitesConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return SitesConfig.model_validate(raw)
