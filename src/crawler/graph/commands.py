"""The graph's commands: `python -m crawler.cli graph ...`

graph seed                    places, sites, amenities, landmarks -> nodes (no model)
graph build [--site SITE]     every listing's node and field edges (no model)
graph seed-check [--out FILE] write the check file of the landmark seed
graph extract [--limit N]     add `extract` jobs for the prefiltered chunks
graph stats                   nodes, edges, extractions, rejects, jobs, model time
graph read [--out FILE]       the model's edges with their evidence, for reading
"""

import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from crawler.core import models as m
from crawler.core.contacts import remove_contacts
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites
from crawler.graph import build, extract, seed, store
from crawler.pipeline.outbox import EXTRACT, is_indexed


def indexed_sites(settings: Settings) -> list[str]:
    sites = load_sites(settings.sites_file)
    return [key for key, site in sites.sites.items() if is_indexed(site, settings)]


def seed_graph(settings: Settings | None = None) -> dict[str, int]:
    settings = settings or get_settings()
    with session_scope() as session:
        return build.sync_seed(session, settings, load_sites(settings.sites_file))


def build_graph(site_key: str | None = None, settings: Settings | None = None) -> dict[str, int]:
    """The seed, then the node and field edges of every indexed listing."""
    settings = settings or get_settings()
    counts = seed_graph(settings)
    keys = [key for key in indexed_sites(settings) if site_key in (None, key)]
    with session_scope() as session:
        ids = list(
            session.scalars(
                select(m.Document.id).where(m.Document.site_key.in_(keys)).order_by(m.Document.id)
            )
        )
    done = 0
    for start in range(0, len(ids), 200):
        with session_scope() as session:
            for document_id in ids[start : start + 200]:
                done += build.sync_listing(session, document_id) == "synced"
    with session_scope() as session:
        counts["listings"] = done
        counts["edges_swept"] = store.sweep_edges(session)
    return counts


# --- The prefilter and the jobs ---------------------------------------------------------


def prefiltered(session: Any, settings: Settings) -> list[tuple[m.Chunk, bool]]:
    """The active chunks the model should read, with "names a seed entry".

    Three kinds of chunk, in the order of their content hash:

    1. a chunk that names a seed entry;
    2. a chunk with a word of nearness or of a project (`extract.HINTS`);
    3. a chunk that names an amenity of the vocabulary, when another
       chunk of the same listing names a seed entry. A listing that the
       graph can reach through a landmark then has its amenities read
       too. The amenities of the other listings are not read: a limit
       stated in `graph/ontology.md`, section 6.
    """
    matcher = seed.Matcher(build.seed_entries(session))
    chunks = list(
        session.scalars(
            select(m.Chunk)
            .where(
                m.Chunk.active.is_(True),
                m.Chunk.setting == settings.graph_setting,
                m.Chunk.site_key.in_(indexed_sites(settings)),
            )
            .order_by(m.Chunk.content_hash, m.Chunk.id)
        )
    )
    named = {chunk.id for chunk in chunks if matcher.mentions(chunk.text)}
    named_documents = {chunk.document_id for chunk in chunks if chunk.id in named}
    out = []
    for chunk in chunks:
        if chunk.id in named or extract.HINTS.search(chunk.text):
            out.append((chunk, chunk.id in named))
        elif chunk.document_id in named_documents and extract.names_any_amenity(chunk.text):
            out.append((chunk, False))
    return out


def enqueue_extract(
    *, limit: int | None = None, generation: int = 0, settings: Settings | None = None
) -> dict[str, int]:
    """One `extract` job per prefiltered chunk.

    The chunks are taken in the order of their content hash, which is
    fixed and has nothing to do with their content. With `limit` (a
    trial), half of the jobs go to chunks that name a seed entry and
    half to the others, so that both kinds are read.
    """
    settings = settings or get_settings()
    with session_scope() as session:
        total = session.scalar(
            select(func.count())
            .select_from(m.Chunk)
            .where(m.Chunk.active.is_(True), m.Chunk.setting == settings.graph_setting)
        )
        candidates = prefiltered(session, settings)
        named = [chunk for chunk, has_name in candidates if has_name]
        others = [chunk for chunk, has_name in candidates if not has_name]
        if limit is None:
            chosen = [chunk for chunk, _ in candidates]
        else:
            half = min(limit // 2, len(named))
            chosen = named[:half] + others[: limit - half]
        added = 0
        for chunk in chosen:
            added += (
                session.execute(
                    insert(m.PipelineJob)
                    .values(
                        kind=EXTRACT,
                        document_id=chunk.document_id,
                        version_id=chunk.version_id,
                        setting=f"{chunk.setting}#{chunk.position}",
                        generation=generation,
                        payload={"chunk_id": chunk.id},
                    )
                    .on_conflict_do_nothing(constraint="uq_pipeline_jobs_once")
                    .returning(m.PipelineJob.id)
                ).scalar_one_or_none()
                is not None
            )
        return {
            "active_chunks": total,
            "prefiltered": len(candidates),
            "naming_a_seed_entry": len(named),
            "chosen": len(chosen),
            "jobs_added": added,
            "generation": generation,
        }


def stats() -> dict[str, Any]:
    with session_scope() as session:
        nodes = dict(
            session.execute(
                select(m.KgNode.type, func.count()).group_by(m.KgNode.type).order_by(m.KgNode.type)
            ).all()
        )
        edges = [
            {"type": type_, "origin": origin, "edges": count}
            for type_, origin, count in session.execute(
                select(m.KgEdge.type, m.KgEdge.origin, func.count())
                .group_by(m.KgEdge.type, m.KgEdge.origin)
                .order_by(m.KgEdge.type)
            )
        ]
        extractions = dict(
            session.execute(
                select(m.KgExtraction.valid, func.count()).group_by(m.KgExtraction.valid)
            ).all()
        )
        rejects = dict(
            session.execute(
                select(m.KgReject.reason, func.count())
                .group_by(m.KgReject.reason)
                .order_by(func.count().desc())
            ).all()
        )
        jobs = dict(
            session.execute(
                select(m.PipelineJob.state, func.count())
                .where(m.PipelineJob.kind == EXTRACT)
                .group_by(m.PipelineJob.state)
            ).all()
        )
        calls = session.execute(
            text(
                "SELECT count(*), coalesce(sum(items), 0), coalesce(sum(seconds), 0), "
                "coalesce(sum(input_tokens), 0), coalesce(sum(output_tokens), 0) "
                "FROM model_calls WHERE role = 'extract'"
            )
        ).one()
        job_seconds = session.execute(
            text(
                "SELECT count(*), avg(seconds), percentile_cont(0.5) WITHIN GROUP "
                "(ORDER BY seconds), max(seconds) FROM pipeline_jobs "
                "WHERE kind = 'extract' AND state = 'done' AND seconds IS NOT NULL"
            )
        ).one()
        return {
            "nodes": nodes,
            "edges": edges,
            "evidence": session.scalar(select(func.count()).select_from(m.KgEvidence)),
            "extractions": {
                "valid": extractions.get(True, 0),
                "invalid": extractions.get(False, 0),
            },
            "rejects": rejects,
            "extract_jobs": jobs,
            "extract_model": {
                "chunks_sent": calls[0],
                "calls": calls[1],
                "seconds": round(calls[2], 1),
                "seconds_per_chunk": round(calls[2] / calls[0], 1) if calls[0] else None,
                "input_tokens": calls[3],
                "output_tokens": calls[4],
            },
            "extract_job_seconds": {
                "jobs": job_seconds[0],
                "mean": round(job_seconds[1], 1) if job_seconds[1] is not None else None,
                "median": round(job_seconds[2], 1) if job_seconds[2] is not None else None,
                "max": round(job_seconds[3], 1) if job_seconds[3] is not None else None,
            },
        }


# --- Files for a person to read ------------------------------------------------------------


def _window(text_: str, start: int, end: int, width: int = 110) -> str:
    left, right = max(0, start - width), min(len(text_), end + width)
    passage = " ".join(text_[left:right].split())
    return ("…" if left else "") + remove_contacts(passage)[0] + ("…" if right < len(text_) else "")


def seed_mentions(session: Any, settings: Settings) -> dict[str, list[dict[str, Any]]]:
    """key -> the listings whose text names the entry, one passage each.

    Found by the seed's names alone (a rule, no model), with the same
    place rule the validator uses.
    """
    entries = seed.load(settings.landmarks_file)
    matcher = seed.Matcher(entries)
    found: dict[str, dict[int, dict[str, Any]]] = defaultdict(dict)
    rows = session.execute(
        select(m.Chunk, m.Document.url, m.Listing.place_id)
        .join(m.Document, m.Document.id == m.Chunk.document_id)
        .join(m.Listing, m.Listing.document_id == m.Chunk.document_id)
        .where(
            m.Chunk.active.is_(True),
            m.Chunk.setting == settings.graph_setting,
            m.Chunk.site_key.in_(indexed_sites(settings)),
        )
        .order_by(m.Chunk.document_id, m.Chunk.position)
    )
    chains: dict[int | None, list[str]] = {}
    for chunk, url, place_id in rows:
        if place_id not in chains:
            chains[place_id] = build.place_chain(session, place_id)
        spans: dict[tuple[int, int], list[seed.Mention]] = defaultdict(list)
        for mention in matcher.mentions(chunk.text):
            spans[(mention.start, mention.end)].append(mention)
        for (start, end), mentions in spans.items():
            entry, _ = seed.resolve([mention.entry for mention in mentions], chains[place_id])
            if entry is not None and chunk.document_id not in found[entry.key]:
                found[entry.key][chunk.document_id] = {
                    "document_id": chunk.document_id,
                    "site": chunk.site_key,
                    "url": url,
                    "place": ", ".join(chains[place_id][:2]),
                    "passage": _window(chunk.text, start, end),
                }
    return {key: list(by_document.values()) for key, by_document in found.items()}


CHECK_HEAD = """# Check of the landmark seed

`graph/landmarks.yaml` lists the landmarks and projects the graph may
use. Every NEAR and IN_PROJECT edge must end at one of them, so a wrong
entry here becomes wrong edges.

For each entry, check four things and put an `x` in one box:

1. the thing exists and the English and Arabic names are right;
2. the other names are ways listings really write it, and none of them
   could mean something else;
3. the place is where it stands (the locality, or the district when the
   places table has no such locality);
4. the listings below really mention it. They were found by the names
   alone, with no model; each shows the passage around the name.

Mark **fix** and write what is wrong after "Note:" when any of the four
is not right. An entry with no listing can stay or go; say which.

{count} entries, {with_listings} of them named by at least one listing,
{pairs} listing mentions in all. It should take about {minutes} minutes.

Marks so far: {right} right, {fix} to fix, {unmarked} not marked. Writing
this file again keeps the marks and the notes. An entry that was changed
after its check shows the change under "Fixed after the check".
"""

_CHECK_LINE = re.compile(r"^Check: \[([ x])\] right   \[([ x])\] fix   Note:.*$")


def marks_of(path: Path) -> dict[str, str]:
    """key -> the "Check:" line a person left in an earlier check file."""
    if not path.exists():
        return {}
    marks: dict[str, str] = {}
    key = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            key = line[4:].split(" (")[0]
        elif key and _CHECK_LINE.match(line):
            marks[key] = line
    return marks


def seed_check(out: Path, settings: Settings | None = None) -> dict[str, Any]:
    """Write the check file of the landmark seed."""
    settings = settings or get_settings()
    entries = seed.load(settings.landmarks_file)
    with session_scope() as session:
        mentions = seed_mentions(session, settings)
        placed = {}
        for entry in entries:
            exact = build.find_place(session, entry.place)
            placed[entry.key] = (
                "in the places table"
                if exact is not None
                else "NOT in the places table: the district is used"
            )
    pairs = sum(len(found) for found in mentions.values())
    with_listings = sum(1 for entry in entries if mentions.get(entry.key))
    marks = marks_of(out)
    blank = "Check: [ ] right   [ ] fix   Note:"
    checks = {entry.key: marks.get(entry.key, blank) for entry in entries}
    right = sum(1 for line in checks.values() if _CHECK_LINE.match(line).group(1) == "x")
    fix = sum(1 for line in checks.values() if _CHECK_LINE.match(line).group(2) == "x")
    lines = [
        CHECK_HEAD.format(
            count=len(entries),
            with_listings=with_listings,
            pairs=pairs,
            minutes=max(10, round((len(entries) * 25 + pairs * 6) / 60 / 5) * 5),
            right=right,
            fix=fix,
            unmarked=len(entries) - right - fix,
        )
    ]
    for entry in entries:
        found = mentions.get(entry.key, [])
        others = [name for name in entry.names if name not in (entry.en, entry.ar)]
        lines += [
            f"### {entry.key} ({entry.kind})",
            "",
            f"- **English:** {entry.en}",
            f"- **Arabic:** {entry.ar}",
            f"- **Other names:** {'; '.join(others) if others else 'none'}",
            f"- **Place:** {', '.join(entry.place)} ({placed[entry.key]})",
        ]
        if entry.only_in:
            lines.append(
                f"- **Read as this entry only for listings in:** {', '.join(entry.only_in)}"
            )
        if entry.note:
            lines.append(f"- **Note in the seed:** {entry.note}")
        lines.append(f"- **Listings that mention it:** {len(found)}")
        for row in found[:12]:
            lines.append(f"  - {row['site']} {row['document_id']} ({row['place']}) <{row['url']}>")
            lines.append(f"    > {row['passage']}")
        if len(found) > 12:
            lines.append(f"  - and {len(found) - 12} more")
        lines += ["", checks[entry.key], ""]
        if entry.fixed:
            lines += [f"Fixed after the check: {entry.fixed}", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    return {
        "file": str(out),
        "entries": len(entries),
        "with_listings": with_listings,
        "listing_mentions": pairs,
        "marked_right": right,
        "marked_fix": fix,
        "without_listings": [entry.key for entry in entries if not mentions.get(entry.key)],
    }


def read_file(out: Path) -> dict[str, Any]:
    """The model's edges with their evidence, and the rejects, for reading by hand."""
    with session_scope() as session:
        rows = session.execute(
            text(
                """
                SELECT e.type, t.type, t.name, e.properties, v.passage, v.document_id,
                       v.chunk_id, d.url, c.text
                FROM kg_edges e
                JOIN kg_nodes t ON t.id = e.target_id
                JOIN kg_evidence v ON v.edge_id = e.id
                JOIN documents d ON d.id = v.document_id
                JOIN chunks c ON c.id = v.chunk_id
                WHERE e.origin = 'model'
                ORDER BY v.document_id, v.chunk_id, e.type, t.name
                """
            )
        ).all()
        rejects = session.execute(
            text(
                "SELECT r.reason, r.detail, r.item, r.document_id, r.chunk_id "
                "FROM kg_rejects r ORDER BY r.reason, r.document_id, r.id"
            )
        ).all()
    by_type = Counter(row[0] for row in rows)
    lines = [
        "# The model's edges, for reading",
        "",
        f"{len(rows)} pieces of evidence: "
        + ", ".join(f"{type_} {count}" for type_, count in sorted(by_type.items()))
        + f". {len(rejects)} rejects.",
        "",
        "Mark each edge: is it true of the listing, as the chunk says it?",
        "",
    ]
    chunk_seen = None
    for type_, _target_type, name, properties, passage, document_id, chunk_id, url, chunk in rows:
        if chunk_id != chunk_seen:
            chunk_seen = chunk_id
            lines += [
                f"## document {document_id}, chunk {chunk_id} <{url}>",
                "",
                "> " + remove_contacts(" ".join(chunk.split()))[0],
                "",
            ]
        distance = f" ({properties['distance']})" if properties.get("distance") else ""
        lines.append(f"- [ ] right  [ ] wrong  **{type_}** -> {name}{distance}: “{passage}”")
    lines += ["", "## Rejects", ""]
    for reason, detail, item, document_id, chunk_id in rejects:
        lines.append(f"- `{reason}` (document {document_id}, chunk {chunk_id}): {detail}; {item}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return {"file": str(out), "evidence": len(rows), "rejects": len(rejects), **by_type}
