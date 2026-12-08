"""The prompt files in `prompts/` (see `prompts/README.md`).

A prompt's version is its file name without `.md`: `answer_rag.v1`.
"""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SYSTEM = "## system"
USER = "## user"


@dataclass(frozen=True)
class Prompt:
    version: str
    system: str
    user: str

    def fill(self, **values: str) -> str:
        """The user part with its {placeholders} filled.

        Only the named placeholders are replaced, so braces inside the
        values (a listing may contain some) are left alone.
        """
        text = self.user
        for name, value in values.items():
            text = text.replace("{" + name + "}", value)
        return text


def parse(version: str, text: str) -> Prompt:
    if text.count(SYSTEM) != 1 or text.count(USER) != 1:
        raise ValueError(f"prompt {version}: needs one '{SYSTEM}' and one '{USER}' heading")
    _, rest = text.split(SYSTEM)
    system, user = rest.split(USER)
    return Prompt(version=version, system=system.strip(), user=user.strip())


@lru_cache
def load(directory: str, version: str) -> Prompt:
    path = Path(directory) / f"{version}.md"
    return parse(version, path.read_text(encoding="utf-8"))
