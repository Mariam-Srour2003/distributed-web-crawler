"""Finding the graph's nodes in a text, by their names (P16 points 5, 6 and 9).

Every node that has names (places, landmarks, projects, amenities,
property types) is found under each of its aliases in `kg_aliases`:
the two names of the places table and its spellings, the Arabic names
of `config/place-names-ar.yaml`, the names of the landmark seed, the
vocabulary. A folded node (a resolver merge) is read as the node it was
folded into, and brings its names with it.

Two uses:

- **the graph mode of `/ask`** finds the entities a question names
  (`Names.find`);
- **retrieval** adds the other spellings of a locality the question
  names in Arabic letters to the keyword search
  (`Names.other_spellings`), so that "الدفوني" also searches "Dfouny"
  (evaluation question S09).

Matching is by whole words, without case, accents, punctuation and
Arabic letter variants (`normalize_alias`). An Arabic word may carry a
particle and the article ("بالكسليك", "والحمرا"). The longest name
wins: "Zouk Mosbeh" is not also "Zouk". No model is called.
"""

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.core.places import normalize_alias

_ARABIC = re.compile(r"[؀-ۿ]")
# Names too common as plain words to be read as a node in a question.
NOT_A_NAME = frozenset({"well", "other", "nahr", "نهر", "سيده", "rent", "sale", "street"})
MAX_WORDS = 6


@dataclass(frozen=True)
class Node:
    id: int
    type: str
    key: str
    name: str
    name_ar: str | None
    level: str | None = None  # of a place


@dataclass(frozen=True)
class Found:
    node: Node
    alias: str  # the words of the text that named it, normalized
    start: int  # word positions in the text
    end: int


def words_of(text_: str) -> list[str]:
    return normalize_alias(text_).split()


def _variants(word: str) -> list[str]:
    """The word, and the word without an Arabic particle and article."""
    if not _ARABIC.search(word):
        return [word]
    out = [word]
    for pattern in (r"^ال", r"^[وفبلك]ال", r"^لل", r"^[وفبلك]"):
        bare = re.sub(pattern, "", word)
        if bare != word and len(bare) >= 2 and bare not in out:
            out.append(bare)
    return out


@dataclass
class Names:
    nodes: dict[int, Node]
    # alias words -> node ids; the first word is the index
    _by_first: dict[str, list[tuple[tuple[str, ...], int]]] = field(default_factory=dict)
    _spellings: dict[int, list[str]] = field(default_factory=dict)

    @classmethod
    def build(cls, nodes: list[Node], aliases: list[tuple[int, str]]) -> "Names":
        """`aliases`: (node id, alias as written). Ids must be canonical nodes."""
        names = cls(nodes={node.id: node for node in nodes})
        by_first: dict[str, set[tuple[tuple[str, ...], int]]] = defaultdict(set)
        spellings: dict[int, dict[str, str]] = defaultdict(dict)
        for node_id, alias in aliases:
            if node_id not in names.nodes:
                continue
            words = tuple(words_of(alias))
            if not words or len(words) > MAX_WORDS or " ".join(words) in NOT_A_NAME:
                continue
            by_first[words[0]].add((words, node_id))
            spellings[node_id].setdefault(" ".join(words), alias)
        names._by_first = {
            first: sorted(found, key=lambda item: (-len(item[0]), item[1]))
            for first, found in by_first.items()
        }
        names._spellings = {node: list(found.values()) for node, found in spellings.items()}
        return names

    def find(self, text_: str, types: frozenset[str] | None = None) -> list[Found]:
        """Every node the text names, the longest names first, no overlap.

        One stretch of words may name several nodes ("LAU" is two
        campuses; "Jbeil" a district and a town): all are returned, for
        the caller to choose.
        """
        words = words_of(text_)
        taken: list[tuple[int, int]] = []
        found: list[Found] = []
        candidates: list[tuple[int, int, tuple[str, ...], int]] = []
        for start, word in enumerate(words):
            for variant in _variants(word):
                for alias, node_id in self._by_first.get(variant, ()):
                    end = start + len(alias)
                    if tuple(words[start + 1 : end]) == alias[1:]:
                        candidates.append((start, end, alias, node_id))
        candidates.sort(key=lambda item: (-(item[1] - item[0]), item[0], item[3]))
        for start, end, alias, node_id in candidates:
            node = self.nodes[node_id]
            if types is not None and node.type not in types:
                continue
            if any(s < end and start < e and (s, e) != (start, end) for s, e in taken):
                continue
            taken.append((start, end))
            if not any(f.node.id == node_id and (f.start, f.end) == (start, end) for f in found):
                found.append(Found(node, " ".join(alias), start, end))
        return sorted(found, key=lambda item: (item.start, item.node.id))

    def spellings(self, node_id: int) -> list[str]:
        return list(self._spellings.get(node_id, ()))

    def other_spellings(self, text_: str, *, limit: int = 8) -> list[str]:
        """The Latin spellings of the localities the text names in Arabic letters.

        One direction only. The sites write most localities in Latin
        letters, even on their Arabic pages, so a place named in Arabic
        misses them; a place named in Latin letters already matches,
        and adding its Arabic name only doubles the weight of the place
        against the rest of the question (measured on the 30 evaluation
        questions: `docs/evidence/evaluation.md`).

        Only localities: a district or a governorate ("بيروت") is in
        too many listings for its other names to help. A name that two
        places share is left out: which one is meant is not known.
        """
        by_span: dict[tuple[int, int], list[Found]] = defaultdict(list)
        for found in self.find(text_, frozenset({"Place"})):
            by_span[(found.start, found.end)].append(found)
        out: list[str] = []
        for group in by_span.values():
            localities = [found for found in group if found.node.level == "locality"]
            if len(localities) != 1 or len(group) != len(localities):
                continue
            if not _ARABIC.search(localities[0].alias):
                continue
            latin = [s for s in self.spellings(localities[0].node.id) if not _ARABIC.search(s)]
            out += [spelling for spelling in latin[:limit] if spelling not in out]
        return out


NAMED_TYPES = ("Place", "Landmark", "Project", "Amenity", "PropertyType")


def load(session: Session, types: tuple[str, ...] = NAMED_TYPES) -> Names:
    """The names of the graph, each alias at the node its node is folded into."""
    rows = session.execute(
        text(
            """
            SELECT n.id, n.type, n.key, n.name, n.name_ar, n.properties->>'level'
            FROM kg_nodes n
            WHERE n.type = ANY(:types) AND n.merged_into IS NULL
            """
        ),
        {"types": list(types)},
    ).all()
    nodes = [Node(*row) for row in rows]
    aliases: list[tuple[int, Any]] = [
        (row[0], row[1])
        for row in session.execute(
            text(
                """
                SELECT coalesce(n.merged_into, n.id), a.alias
                FROM kg_aliases a JOIN kg_nodes n ON n.id = a.node_id
                WHERE n.type = ANY(:types)
                ORDER BY a.id
                """
            ),
            {"types": list(types)},
        )
    ]
    return Names.build(nodes, aliases)
