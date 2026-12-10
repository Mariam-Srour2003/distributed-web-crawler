"""How many model edges each fix of the landmark seed changed (P16, entry #79).

The seed check of 2026-12-09 ended in seven fixes of
`graph/landmarks.yaml`. This script measures each one on the stored
answers of the model, with no model call: every active chunk that has a
cached answer is validated twice, once with the seed as it is now and
once with the same seed in which ONE entry is put back to what it was
before the check. The facts that differ are what that fix changed.

Usage (inside a container that reaches the database):

    git show b037bb8:graph/landmarks.yaml > /tmp/landmarks-before.yaml
    python scripts/seed_fix_effect.py /tmp/landmarks-before.yaml

It prints one JSON object: per fixed entry, the edges the fix added and
the edges it removed, as (document id, edge type, target).
"""

import json
import sys
from pathlib import Path

from sqlalchemy import select

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.graph import build, extract, seed


def facts_of(rows: list[tuple], matcher: seed.Matcher) -> set[tuple[int, str, str]]:
    found = set()
    for document_id, chunk_text, chain, output in rows:
        for fact in extract.validate(output, chunk_text, chain, matcher).facts:
            found.add((document_id, fact.edge, fact.target_key))
    return found


def main(before_file: str) -> None:
    settings = get_settings()
    now = seed.load(settings.landmarks_file)
    before = {entry.key: entry for entry in seed.load(Path(before_file))}
    fixed = [entry for entry in now if entry.fixed]
    model = extract.model_name(settings)
    with session_scope() as session:
        chunks = session.execute(
            select(m.Chunk, m.KgExtraction)
            .join(m.KgExtraction, m.KgExtraction.content_hash == m.Chunk.content_hash)
            .where(
                m.Chunk.active,
                m.Chunk.setting == settings.graph_setting,
                m.KgExtraction.model == model,
                m.KgExtraction.valid,
            )
        ).all()
        chains: dict[int | None, list[str]] = {}
        rows = []
        for chunk, extraction in chunks:
            listing = session.get(m.Listing, chunk.document_id)
            place_id = listing.place_id if listing else None
            if place_id not in chains:
                chains[place_id] = build.place_chain(session, place_id)
            rows.append((chunk.document_id, chunk.text, chains[place_id], extraction.output))
    with_fixes = facts_of(rows, seed.Matcher(now))
    report = {"chunks_with_a_cached_answer": len(rows), "edges_now": len(with_fixes), "fixes": {}}
    for entry in fixed:
        old = before.get(entry.key)
        if old is None:
            report["fixes"][entry.key] = {"note": "not in the seed before the check"}
            continue
        undone = [old if item.key == entry.key else item for item in now]
        without = facts_of(rows, seed.Matcher(undone))
        added = sorted(with_fixes - without)
        removed = sorted(without - with_fixes)
        report["fixes"][entry.key] = {
            "fix": entry.fixed,
            "edges_added": len(added),
            "edges_removed": len(removed),
            "added": added,
            "removed": removed,
            "place_before": old.place,
            "place_now": entry.place,
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
