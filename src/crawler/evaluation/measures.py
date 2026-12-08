"""The measures of the evaluation (P15, brief Part B). Pure functions.

- **Recall@5**: the share of a question's expected properties that are in
  the top 5 of the fused ranking (before the sources are balanced across
  sites). "Hit@5" is the brief's wording: at least one is there. A
  question with more than five expected properties can reach 1.0 only
  with five of them, so the share is over min(expected, 5).
- **Refusals**, both sides: refused when it should answer, answered when
  it should refuse.
- **Correctness** by the judge: correct 1, partly correct 0.5, wrong 0.
  A refusal of an answerable question is wrong without asking the
  judge; a refusal of an unanswerable one is correct.
- **Agreement** of the judge with the hand check, and **citation
  precision** (cited sources that hold their statement), on the answers
  checked by hand.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

TOP = 5
SCORES = {"correct": 1.0, "partly_correct": 0.5, "wrong": 0.0}
SCORES_ORDER = ("correct", "partly_correct", "wrong")


def recall_at(expected: Sequence[str], ranking: Sequence[str], k: int = TOP) -> float | None:
    """Share of the expected properties in the top k; None without any expected."""
    wanted = list(dict.fromkeys(expected))
    if not wanted:
        return None
    top = set(ranking[:k])
    found = sum(1 for prop in wanted if prop in top)
    return found / min(len(wanted), k)


def hit_at(expected: Sequence[str], ranking: Sequence[str], k: int = TOP) -> bool | None:
    """At least one expected property in the top k; None without any expected."""
    if not expected:
        return None
    return bool(set(expected) & set(ranking[:k]))


@dataclass(frozen=True)
class Refusals:
    should_refuse: int  # unanswerable questions
    refused_right: int  # unanswerable and refused
    answered_wrongly: int  # unanswerable but answered
    should_answer: int  # answerable questions
    refused_wrongly: int  # answerable but refused

    @property
    def refusal_rate(self) -> float | None:
        """The brief's measure: share of unanswerable questions refused."""
        return self.refused_right / self.should_refuse if self.should_refuse else None

    @property
    def false_refusal_rate(self) -> float | None:
        return self.refused_wrongly / self.should_answer if self.should_answer else None


def refusals(pairs: Iterable[tuple[bool, bool]]) -> Refusals:
    """From (should refuse, was refused) pairs."""
    counts = {"sr": 0, "rr": 0, "aw": 0, "sa": 0, "rw": 0}
    for should, was in pairs:
        if should:
            counts["sr"] += 1
            counts["rr" if was else "aw"] += 1
        else:
            counts["sa"] += 1
            if was:
                counts["rw"] += 1
    return Refusals(counts["sr"], counts["rr"], counts["aw"], counts["sa"], counts["rw"])


def verdict_for(should_refuse: bool, refused: bool, judged: str | None) -> str | None:
    """The correctness verdict of one question; None if the judge has not run."""
    if should_refuse:
        return "correct" if refused else "wrong"
    if refused:
        return "wrong"
    return judged


def mean(values: Iterable[float | None]) -> float | None:
    numbers = [value for value in values if value is not None]
    return sum(numbers) / len(numbers) if numbers else None


def score(verdicts: Iterable[str | None]) -> float | None:
    return mean(SCORES[v] if v is not None else None for v in verdicts)


def agreement(pairs: Iterable[tuple[str, str]]) -> tuple[int, int]:
    """(agreeing, compared) over (judge, hand) verdict pairs."""
    compared = agreeing = 0
    for judge, hand in pairs:
        compared += 1
        agreeing += judge == hand
    return agreeing, compared


def citation_precision(marks: Iterable[bool]) -> float | None:
    """Share of cited sources that hold their statement."""
    values = list(marks)
    return sum(values) / len(values) if values else None
