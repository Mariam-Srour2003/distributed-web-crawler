"""Adds up tokens, time and cost per model, for the cost report of the brief.

`Meter` keeps totals in memory (for one run of a script). `write_call`
writes one call to the `model_calls` table, inside the transaction that
stores the call's result, so a call is counted if and only if its result
was kept (decision D-077, P13).
"""

from collections import defaultdict

from sqlalchemy.orm import Session

from crawler.models.interface import Usage


def write_call(
    session: Session, *, role: str, model: str, items: int, usage: Usage, job_id: int | None
) -> None:
    from crawler.core import models as m

    session.add(
        m.ModelCall(
            role=role,
            model=model,
            job_id=job_id,
            items=items,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            seconds=usage.seconds,
            cost_usd=usage.cost_usd,
        )
    )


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
