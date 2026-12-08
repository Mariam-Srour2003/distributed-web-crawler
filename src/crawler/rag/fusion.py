"""Reciprocal rank fusion (Cormack, Clarke and Buettcher, 2009).

Each ranking gives a hit the score 1 / (k + position), positions
counted from 1; a hit's fused score is the sum over the rankings it is
in. Only positions are used, never the raw scores, so a keyword rank
(`ts_rank`, unbounded) and a cosine distance (0 to 2) can be fused
without scaling one to the other. k = 60 is the paper's value: it keeps
the first places of one ranking from outweighing everything else.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Fused:
    key: str
    score: float
    # ranking name -> position in it (from 1); a ranking without the hit is absent.
    positions: dict[str, int]


def rrf(rankings: dict[str, list[str]], k: int = 60) -> list[Fused]:
    """Fuse rankings of keys, best first. A key repeated in one ranking counts once."""
    return rrf_at({name: list(enumerate(keys, start=1)) for name, keys in rankings.items()}, k)


def rrf_at(rankings: dict[str, list[tuple[int, str]]], k: int = 60) -> list[Fused]:
    """The same, with each key's own position: a ranking may skip places.

    The vector side gives its top N plus a few hits of each site from
    further down, at their true positions (`retrieve.fuse`).
    """
    scores: dict[str, float] = {}
    positions: dict[str, dict[str, int]] = {}
    for name, ranked in rankings.items():
        for position, key in ranked:
            seen = positions.setdefault(key, {})
            if name in seen:
                continue
            seen[name] = position
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + position)
    # Ties: the better single position first, then the key, so the order is stable.
    order = sorted(scores, key=lambda key: (-scores[key], min(positions[key].values()), key))
    return [Fused(key=key, score=scores[key], positions=positions[key]) for key in order]
