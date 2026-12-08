"""The prompt files in `prompts/` (see `prompts/README.md`).

A prompt's version is its file name without `.md`: `answer_rag.v1`.
"""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SYSTEM = "## system"
USER = "## user"
RETRY = "## retry"


@dataclass(frozen=True)
class Prompt:
    version: str
    system: str
    user: str
    # Added to the user part when the job asks a second time (optional).
    retry: str = ""

    def fill(self, **values: str) -> str:
        """The user part with its {placeholders} filled.

        Only the named placeholders are replaced, so braces inside the
        values (a listing may contain some) are left alone.
        """
        return _fill(self.user, values)

    def fill_retry(self, **values: str) -> str:
        """The retry part with its {placeholders} filled."""
        return _fill(self.retry, values)


def _fill(template: str, values: dict[str, str]) -> str:
    text = template
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    return text


def parse(version: str, text: str) -> Prompt:
    if text.count(SYSTEM) != 1 or text.count(USER) != 1:
        raise ValueError(f"prompt {version}: needs one '{SYSTEM}' and one '{USER}' heading")
    if text.count(RETRY) > 1:
        raise ValueError(f"prompt {version}: at most one '{RETRY}' heading")
    _, rest = text.split(SYSTEM)
    system, user = rest.split(USER)
    retry = ""
    if RETRY in user:
        user, retry = user.split(RETRY)
    return Prompt(version=version, system=system.strip(), user=user.strip(), retry=retry.strip())


@lru_cache
def load(directory: str, version: str) -> Prompt:
    path = Path(directory) / f"{version}.md"
    return parse(version, path.read_text(encoding="utf-8"))
