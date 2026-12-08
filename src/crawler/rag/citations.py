"""The check of an answer's citations, after the model answered (decision D-092).

The model sees its sources numbered [1] to [n] and cites them by number,
in the text and in its `citations` list. The markers in the text are
what the reader sees, so they decide: a number only in the list is
ignored when the text has markers (on `lr-dev` the model listed an
office for sale that its text never used). Only a text without any
marker falls back to the list. A number is valid only if it names one
of the sources it was given, which are retrieved chunks; the
links shown to the reader are built from those chunks, never from text
the model wrote. Invalid numbers are dropped, and their markers taken
out of the text. An answer with no valid citation left is not shown as
an answer.
"""

import re
from dataclasses import dataclass

MARKER = re.compile(r"\s?\[(\d{1,3})\]")


@dataclass(frozen=True)
class Checked:
    text: str
    # Valid source numbers, in the order they are first cited.
    cited: list[int]
    # Numbers that name no source.
    dropped: list[int]

    @property
    def supported(self) -> bool:
        return bool(self.cited)


def check_citations(text: str, listed: list[int], sources: int) -> Checked:
    """Keep the citations that name one of the `sources` (numbered from 1)."""
    in_text = [int(number) for number in MARKER.findall(text)]
    numbers = list(dict.fromkeys(in_text or listed))
    cited = [number for number in numbers if 1 <= number <= sources]
    dropped = [number for number in numbers if not 1 <= number <= sources]

    def keep(match: re.Match[str]) -> str:
        return match.group(0) if 1 <= int(match.group(1)) <= sources else ""

    return Checked(text=MARKER.sub(keep, text).strip(), cited=cited, dropped=dropped)
