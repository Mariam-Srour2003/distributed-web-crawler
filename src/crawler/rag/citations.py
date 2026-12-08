"""The check of an answer's citations, after the model answered (D-092, D-095).

The model sees its sources numbered [1] to [n] and cites them by number
in its text. Only the markers in the text count: they are what the
reader sees next to each statement. The `citations` list of the model's
JSON is not used for this check (on `lr-dev` an Arabic answer with no
marker listed all 8 sources, and the page showed offices in Antelias
and Dora as citations of an answer about Jal El Dib). A number is valid
only if it names one of the sources it was given, which are retrieved
chunks; the links shown to the reader are built from those chunks,
never from text the model wrote. Invalid numbers are dropped, and their
markers taken out of the text. An answer with no valid marker left is
not shown as an answer (the job asks once more first, see `answer`).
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


def check_citations(text: str, sources: int) -> Checked:
    """Keep the markers that name one of the `sources` (numbered from 1)."""
    numbers = list(dict.fromkeys(int(number) for number in MARKER.findall(text)))
    cited = [number for number in numbers if 1 <= number <= sources]
    dropped = [number for number in numbers if not 1 <= number <= sources]

    def keep(match: re.Match[str]) -> str:
        return match.group(0) if 1 <= int(match.group(1)) <= sources else ""

    return Checked(text=MARKER.sub(keep, text).strip(), cited=cited, dropped=dropped)
