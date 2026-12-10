"""The fresh reading of the model's edges (P16, entry #79).

After the long run, a sample of the model's edges is read by hand to
measure how many are right. The sample is chosen by a rule that was
written here, and committed, while the run was still going and before
any of its edges was looked at:

- only edges of origin `model`, of the three types the model gives:
  `NEAR`, `HAS_AMENITY`, `IN_PROJECT`;
- none of whose evidence comes from one of the 62 chunks of the trial:
  an answer of the model stored before `TRIAL_END` is a trial answer
  (the trial ran on 2026-12-08, the long run began on 2026-12-09);
- per type, the edges are put in the order of
  `sha256("reading:" + type + ":" + listing key + ":" + target key)`
  and the first `count` (20) are taken, or all when there are fewer.

The order depends on nothing that can be seen in an edge's text, so the
sample is not the easiest 20. The file keeps the marks when it is
written again; no rule is written from these 60 edges (they are the
measure: a rule is judged on other chunks).
"""

import hashlib
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import text

from crawler.core.db import session_scope
from crawler.graph import ontology

TRIAL_END = datetime(2026, 12, 9, 0, 0, tzinfo=UTC)
TYPES = (ontology.NEAR, ontology.HAS_AMENITY, ontology.IN_PROJECT)
VERDICTS = ("right", "wrong", "mention")
BLANK = "Reading: [ ] right   [ ] wrong   [ ] mention, not nearness   Note:"
LINE = re.compile(
    r"^Reading: \[([ x])\] right   \[([ x])\] wrong   \[([ x])\] mention, not nearness   Note:.*$"
)

HEAD = """# Fresh reading of the model's edges

Written by `crawler graph reading`. The rule that chose these edges was
fixed before any of them was seen (`src/crawler/graph/reading.py`): per
edge type, the model's edges that do not come from the 62 trial chunks,
in the order of a hash of (type, listing, target), the first {count}.

- **right**: the listing says what the edge says.
- **wrong**: it does not (wrong thing, a negation, another property).
- **mention, not nearness** (NEAR only): the listing names the landmark
  without saying the property is near it ("perfect for LAU students",
  "NDU highway"). Counted apart, and not as right.

The marks of 2026-12-09 were made by Claude, the pair programmer, who
read every edge against the text shown under it. Mariam has not marked
this file; a mark she changes is kept when the file is written again.

| Edge type | Model edges outside the trial | Read | Right | Wrong | Mention | Not marked |
|---|---|---|---|---|---|---|
{rows}

"""

_EDGES = """
SELECT e.id, e.type, l.key, t.key, t.name, e.properties,
       (SELECT count(*) FROM kg_evidence v WHERE v.edge_id = e.id) AS evidence
FROM kg_edges e
JOIN kg_nodes l ON l.id = e.source_id
JOIN kg_nodes t ON t.id = e.target_id
WHERE e.origin = 'model' AND e.type = ANY(:types)
  AND NOT EXISTS (
      SELECT 1 FROM kg_evidence v JOIN kg_extractions x ON x.id = v.extraction_id
      WHERE v.edge_id = e.id AND x.created_at < :trial_end
  )
"""

_EVIDENCE = """
SELECT v.edge_id, v.passage, c.text, d.url, d.site_key,
       coalesce(dv.title, ''), concat_ws(', ', p.name_en, pd.name_en)
FROM kg_evidence v
JOIN documents d ON d.id = v.document_id
JOIN document_versions dv ON dv.id = v.version_id
LEFT JOIN chunks c ON c.id = v.chunk_id
LEFT JOIN listings l ON l.document_id = v.document_id
LEFT JOIN places p ON p.id = l.place_id
LEFT JOIN places pd ON pd.id = p.parent_id
WHERE v.edge_id = ANY(:edges)
ORDER BY v.id
"""


def order(edge_type: str, listing_key: str, target_key: str) -> str:
    """The place of an edge in the sample: a hash of what names it."""
    return hashlib.sha256(f"reading:{edge_type}:{listing_key}:{target_key}".encode()).hexdigest()


def choose(edges: list[tuple[Any, ...]], count: int) -> dict[str, list[tuple[Any, ...]]]:
    """Per type, the first `count` edges in hash order. `edges`: rows of `_EDGES`."""
    chosen: dict[str, list[tuple[Any, ...]]] = {}
    for edge_type in TYPES:
        of_type = [edge for edge in edges if edge[1] == edge_type]
        of_type.sort(key=lambda edge: order(edge[1], edge[2], edge[3]))
        chosen[edge_type] = of_type[:count]
    return chosen


def marks_of(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    marks: dict[str, str] = {}
    key = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            key = line[4:].strip()
        elif key and LINE.match(line):
            marks[key] = line
    return marks


def verdict(line: str) -> str | None:
    match = LINE.match(line)
    if not match:
        return None
    crossed = [name for name, mark in zip(VERDICTS, match.groups(), strict=True) if mark == "x"]
    return crossed[0] if len(crossed) == 1 else None


def around(chunk: str, passage: str, width: int = 260) -> str:
    """The chunk's text around the passage, on one line."""
    flat = " ".join(chunk.split())
    at = flat.lower().find(" ".join(passage.split()).lower())
    if at < 0:
        return flat[: 2 * width]
    start, end = max(0, at - width), min(len(flat), at + len(passage) + width)
    return ("…" if start else "") + flat[start:end] + ("…" if end < len(flat) else "")


def write(out: Path, count: int = 20) -> dict[str, Any]:
    with session_scope() as session:
        edges = [
            tuple(row)
            for row in session.execute(text(_EDGES), {"types": list(TYPES), "trial_end": TRIAL_END})
        ]
        chosen = choose(edges, count)
        ids = [edge[0] for of_type in chosen.values() for edge in of_type]
        evidence: dict[int, list[tuple[Any, ...]]] = {}
        if ids:
            for row in session.execute(text(_EVIDENCE), {"edges": ids}):
                evidence.setdefault(row[0], []).append(tuple(row))
    totals = Counter(edge[1] for edge in edges)
    marks = marks_of(out)
    body: list[str] = []
    rows: list[str] = []
    result: dict[str, Any] = {"file": str(out), "by_type": {}}
    for edge_type in TYPES:
        counted: Counter[str] = Counter()
        body += [f"## {edge_type}", ""]
        for number, edge in enumerate(chosen[edge_type], start=1):
            edge_id, _type, listing_key, target_key, target_name, properties, _n = edge
            title = f"{edge_type} {listing_key} -> {target_key}"
            line = marks.get(title, BLANK)
            counted[verdict(line) or "unmarked"] += 1
            pieces = evidence.get(edge_id, [])
            first = pieces[0] if pieces else None
            distance = (properties or {}).get("distance")
            body += [f"### {title}", ""]
            body.append(
                f"{number} of {len(chosen[edge_type])}. Edge {edge_id}: listing {listing_key} "
                f"{edge_type} **{target_name}**" + (f" (distance: {distance})" if distance else "")
            )
            if first:
                body += [
                    "",
                    f"- Listing: {first[5]} ({first[4]}, {first[6] or 'no place'}) <{first[3]}>",
                    f"- Evidence: “{first[1]}”",
                    f"- In the text: {around(first[2] or '', first[1])}",
                ]
                for other in pieces[1:3]:
                    body.append(f"- Also: “{other[1]}”")
            body += ["", line, ""]
        rows.append(
            f"| {edge_type} | {totals.get(edge_type, 0)} | {len(chosen[edge_type])} | "
            f"{counted['right']} | {counted['wrong']} | {counted['mention']} | "
            f"{counted['unmarked']} |"
        )
        result["by_type"][edge_type] = {
            "outside_trial": totals.get(edge_type, 0),
            "read": len(chosen[edge_type]),
            **{name: counted[name] for name in (*VERDICTS, "unmarked")},
        }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        HEAD.format(count=count, rows="\n".join(rows)) + "\n".join(body),
        encoding="utf-8",
        newline="\n",
    )
    return result
