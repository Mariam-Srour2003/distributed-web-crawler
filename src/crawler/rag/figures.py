"""The check of an answer's figures, after the model answered (decision D-096).

On `lr-dev` the model wrote "$15,000/year" for a listing that says
$18,000/year: the citation was right, the figure was not. So every
price or size in the answer must be found in the text of a source cited
in the same sentence.

- **A figure** is a number next to a currency or an area unit ("$2,500",
  "2500$", "75 m²", "٧٥ متر"), or any number of three digits or more.
  Small bare numbers ("2 bedrooms", "[3]", "1 parking space") are left
  alone.
- **Digits only**: "2,000", "2000", "2.000" and "٢٠٠٠" are the same
  figure. Separators and the script of the digits are ignored.
- **Its own citation**: sentences end at ". ! ? ؟" or a line break, and
  markers right after the end of a sentence ("... $500. [1]") belong to
  it. Within a sentence, a figure is checked against the groups of
  markers next to it: the nearest group after it ("$15,000/year [4]")
  and the nearest before it ("the chalet in source [1] costs 1250$");
  it must be in one of their sources.
  The model lists several listings in one sentence, separated by
  commas; checked against every marker of the sentence, "$15,000/year
  [4]" passed in P14 because source [6] held 15,000 (decision D-096).
  A figure in a sentence with no marker cannot be checked and counts as
  unsupported.
- A figure supported by a source counts once it appears there as a
  number; the check does not read meaning ("per month" against "per
  year"), it catches figures the sources do not contain.
"""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass

# A number: digits in any script, with thousands or decimal separators
# inside (ASCII or Arabic).
NUMBER = re.compile(r"\d(?:[\d,.٫٬،]*\d)?")
MARKER = re.compile(r"\[(\d{1,3})\]")
# A sentence ends at . ! ? ؟ followed by a space or the end, or at a line break.
SENTENCE_END = re.compile(r"(?<=[.!?؟])\s+|\n+")
LEADING_MARKERS = re.compile(r"^((?:\s*\[\d{1,3}\])+)")

CURRENCY = re.compile(
    r"(?:\$|US\$|USD|usd|LBP|L\.L\.?|€|EUR|دولار|ل\.ل|\bdollars?\b)", re.IGNORECASE
)
UNIT = re.compile(
    r"^\s*(?:m²|m2|sqm|sq\.?\s?m|square\s+met|meters?\b|metres?\b|م²|م2|متر|مترا|مترًا)",
    re.IGNORECASE,
)
MIN_BARE_DIGITS = 3
WINDOW = 6


def digits(number: str) -> str:
    """The digits of a number, in ASCII, without separators."""
    return "".join(str(unicodedata.decimal(char)) for char in number if char.isdecimal())


def numbers_in(text: str) -> set[str]:
    """Every number of a text, digits only."""
    return {digits(match.group(0)) for match in NUMBER.finditer(text)}


def _is_figure(text: str, start: int, end: int, value: str) -> bool:
    if len(value) >= MIN_BARE_DIGITS:
        return True
    before = text[max(0, start - WINDOW) : start]
    after = text[end : end + WINDOW + 8]
    return bool(CURRENCY.search(before) or CURRENCY.match(after.lstrip()) or UNIT.match(after))


def _figures(sentence: str) -> list[tuple[str, str, int]]:
    """(as written, digits, position) of each figure; markers are not figures."""
    clean = MARKER.sub(lambda match: " " * len(match.group(0)), sentence)
    found = []
    for match in NUMBER.finditer(clean):
        value = digits(match.group(0))
        if value and _is_figure(clean, match.start(), match.end(), value):
            found.append((match.group(0), value, match.start()))
    return found


def figures_in(sentence: str) -> list[tuple[str, str]]:
    """(as written, digits) of each figure in a sentence."""
    return [(written, value) for written, value, _ in _figures(sentence)]


def marker_groups(sentence: str) -> list[tuple[int, list[int]]]:
    """(start, numbers) of each run of adjacent markers, such as "[1][3]"."""
    groups: list[tuple[int, list[int]]] = []
    end = -1
    for match in MARKER.finditer(sentence):
        if groups and not sentence[end : match.start()].strip():
            groups[-1][1].append(int(match.group(1)))
        else:
            groups.append((match.start(), [int(match.group(1))]))
        end = match.end()
    return groups


def own_markers(groups: list[tuple[int, list[int]]], position: int) -> list[int]:
    """The markers next to a figure at `position`: the nearest group before and after."""
    before = [numbers for start, numbers in groups if start < position]
    after = [numbers for start, numbers in groups if start > position]
    return (before[-1] if before else []) + (after[0] if after else [])


def sentences(text: str) -> list[str]:
    """The sentences of an answer; leading markers go back to the sentence before."""
    parts = [part for part in SENTENCE_END.split(text) if part.strip()]
    joined: list[str] = []
    for part in parts:
        leading = LEADING_MARKERS.match(part)
        if leading and joined:
            joined[-1] += leading.group(1)
            part = part[leading.end() :]
        if part.strip():
            joined.append(part.strip())
    return joined


@dataclass(frozen=True)
class Unsupported:
    figure: str
    sentence: str
    cited: list[int]

    def as_dict(self) -> dict[str, object]:
        return {"figure": self.figure, "sentence": self.sentence, "cited": self.cited}


def check_figures(text: str, source_texts: Mapping[int, str]) -> list[Unsupported]:
    """The figures of `text` that no source cited in their sentence contains."""
    known = {number: numbers_in(body) for number, body in source_texts.items()}
    missing = []
    for sentence in sentences(text):
        groups = marker_groups(sentence)
        for written, value, position in _figures(sentence):
            cited = own_markers(groups, position)
            if not any(value in known.get(number, set()) for number in cited):
                missing.append(Unsupported(figure=written, sentence=sentence, cited=cited))
    return missing
