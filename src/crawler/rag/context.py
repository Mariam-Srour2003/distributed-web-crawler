"""Which retrieved hits become an answer's sources (decision D-093).

The fused hits are taken best first, with two rules when two or more
sites have hits:

1. every site with a hit gets its best hit (as long as there are places
   for all of them, the sites whose best hit ranks higher first);
2. after that, one site may fill at most `max_share` of the places (at
   least one).

Places that the other sites cannot fill, because they have no more hits,
go back to the best remaining hits. So one site never takes every place
while another site has something to offer, and a question that needs
two sites gets sources from both. The sources keep their fused order.
"""

import math
from collections import Counter
from collections.abc import Callable


def pick_balanced[T](
    items: list[T], site_of: Callable[[T], str], n: int, max_share: float
) -> list[T]:
    """At most n items, in their order, balanced across sites as described above."""
    first: dict[str, int] = {}
    for index, item in enumerate(items):
        first.setdefault(site_of(item), index)
    if len(first) < 2:
        return items[:n]
    cap = max(1, math.floor(n * max_share))
    chosen = set(sorted(first.values())[:n])
    per_site: Counter[str] = Counter(site_of(items[index]) for index in chosen)
    held: list[int] = []
    for index, item in enumerate(items):
        if len(chosen) == n:
            break
        if index in chosen:
            continue
        site = site_of(item)
        if per_site[site] < cap:
            chosen.add(index)
            per_site[site] += 1
        else:
            held.append(index)
    for index in held:
        if len(chosen) == n:
            break
        chosen.add(index)
    return [items[index] for index in sorted(chosen)]
