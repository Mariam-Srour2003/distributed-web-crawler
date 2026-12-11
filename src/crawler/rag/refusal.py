"""When the system says it does not know (decision D-092).

Two signals, either one is enough:

1. **Retrieval**: no chunk is close enough to the question. If the best
   cosine distance is above `rag_max_distance`, the model is not called
   at all. The keyword side does not count here: hybrid keyword
   matching uses OR (see `retrieve`), and words like "rent" match
   almost every listing.
2. **The model**: it is asked to set `found` to false when its sources do
   not hold the answer. A model answer with no valid citation is also
   refused (`citations`). So is an answer in which every sentence only
   says that the sources do not hold it, whatever `found` says: U03 of
   the evaluation ("The listings do not provide information about the
   owner's identity or phone number [1][2]") came with `found` true and
   was counted as an answer (entry #82). An answer with one sentence
   that gives something stays an answer.
"""

import re

from crawler.rag.figures import sentences

RETRIEVAL = "retrieval"
MODEL = "model"
NO_VALID_CITATION = "no_valid_citation"
SAID_NOT_FOUND = "said_not_found"

# A sentence that only says the sources lack something. Read on the
# sentence without its markers; it must be the whole of what it says.
_NOT_FOUND = re.compile(
    r"\b(?:do(?:es)?|did) not (?:provide|mention|state|specify|give|include|contain|say|list)"
    r"|\bno (?:information|mention|details?|data)\b"
    r"|\bnot (?:mentioned|stated|specified|provided|given|available|listed)\b"
    r"|\bnone of the (?:sources|listings)\b"
    r"|لا (?:تذكر|يذكر|تحتوي|يحتوي|تتضمن|يتضمن|توجد|يوجد|تقدم|يقدم)"
    r"|غير (?:مذكور|متوفر|متوفرة|مذكورة)"
    r"|لم (?:تذكر|يذكر|يرد|ترد)",
    re.IGNORECASE,
)
_MARKERS = re.compile(r"\s*\[\d+(?:\s*,\s*\d+)*\]")
_FIGURE = re.compile(r"\d")


def says_only_not_found(text: str) -> bool:
    """True if every sentence of an answer only says the sources lack it. Pure.

    A sentence that carries a figure gives something, and keeps the
    answer an answer.
    """
    parts = [_MARKERS.sub("", part).strip() for part in sentences(text or "")]
    parts = [part for part in parts if part]
    return bool(parts) and all(
        _NOT_FOUND.search(part) and not _FIGURE.search(part) for part in parts
    )


def refuse_before_model(best_distance: float | None, max_distance: float) -> bool:
    """True if retrieval alone shows that the sources cannot hold the answer."""
    return best_distance is None or best_distance > max_distance


def refusal_after_model(found: bool, supported: bool, text: str = "") -> str | None:
    """The reason to refuse a model's answer, or None to show it."""
    if not found:
        return MODEL
    if says_only_not_found(text):
        return SAID_NOT_FOUND
    if not supported:
        return NO_VALID_CITATION
    return None
