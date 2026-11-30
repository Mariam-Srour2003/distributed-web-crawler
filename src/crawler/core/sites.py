"""The site configuration file.

In this phase it only names the sites, their hosts and their fetcher,
which is enough to give each site its own queue. The crawl rules
(start URLs, pagination, selectors) are added in later phases.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

QUEUE_PREFIX = "site."


class Site(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    fetcher: Literal["http", "browser"]
    allowed_hosts: list[str] = Field(min_length=1)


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
        return [f"{QUEUE_PREFIX}{key}" for key in sorted(self.sites)]


def load_sites(path: str | Path) -> SitesConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return SitesConfig.model_validate(raw)
