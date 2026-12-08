"""Adds up tokens, time and cost per model, for the cost report of the brief.

In P11 the totals stay in memory. P13 writes each call to a table, so the
cost of indexing can be measured on a sample before any full run
(decision D-077).
"""

from collections import defaultdict

from crawler.models.interface import Usage


class Meter:
    def __init__(self) -> None:
        self._totals: dict[str, Usage] = defaultdict(Usage)
        self._calls: dict[str, int] = defaultdict(int)

    def record(self, model_name: str, usage: Usage) -> None:
        self._totals[model_name] = self._totals[model_name] + usage
        self._calls[model_name] += 1

    def totals(self) -> dict[str, tuple[int, Usage]]:
        """model name -> (number of calls, summed usage)."""
        return {name: (self._calls[name], usage) for name, usage in self._totals.items()}

    def total(self) -> Usage:
        summed = Usage()
        for usage in self._totals.values():
            summed = summed + usage
        return summed
