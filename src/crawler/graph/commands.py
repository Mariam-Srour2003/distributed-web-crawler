"""The graph's commands: `python -m crawler.cli graph ...`

graph seed                    places, sites, amenities, landmarks -> nodes (no model)
graph build [--site SITE]     every listing's node and field edges (no model)
graph seed-check [--out FILE] write the check file of the landmark seed
graph extract [--limit N]     add `extract` jobs for the prefiltered chunks
graph reapply                 apply the cached model answers again (no model call)
graph stats                   nodes, edges, extractions, rejects, jobs, model time
graph read [--out FILE]       the model's edges with their evidence, for reading
graph resolve                 apply the resolver's rules: merges, with their reasons
graph merges-check [--out F]  write the check file of 20 merges
graph unmerge ID [--redo]     undo one merge by hand (or make it again)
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
from crawler.graph import build, extract, links, resolve, seed, store, update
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
    done = gone = 0
    for start in range(0, len(ids), 200):
        with session_scope() as session:
            for document_id in ids[start : start + 200]:
                document = session.get(m.Document, document_id)
                if not update.is_shown(session, document):
                    # A page the site no longer shows has no node (point 8).
                    gone += update.remove_listing(session, document_id)["listing"]
                    continue
                done += build.sync_listing(session, document_id, settings) == "synced"
    with session_scope() as session:
        counts["listings"] = done
        counts["removed_listings_dropped"] = gone
        counts["edges_swept"] = store.sweep_edges(session)
    return counts


# --- The prefilter and the jobs ---------------------------------------------------------


def prefiltered(session: Any, settings: Settings) -> list[tuple[m.Chunk, bool]]:
    """The active chunks the model should read (`extract.select_chunks`).

    In the order of their content hash, which is fixed and has nothing
    to do with what they say.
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
    return extract.select_chunks(chunks, matcher)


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


def _model_edges(session: Any) -> dict[str, int]:
    rows = session.execute(
        text(
            "SELECT e.type || CASE WHEN e.properties ? 'rule' "
            "THEN ' (rule ' || (e.properties->>'rule') || ')' ELSE '' END, count(*) "
            "FROM kg_edges e WHERE e.origin = 'model' GROUP BY 1 ORDER BY 1"
        )
    ).all()
    return {name: count for name, count in rows}


def reapply(settings: Settings | None = None) -> dict[str, Any]:
    """Validate every cached model answer again and store what it gives now.

    For a change of the seed or of a validation rule: the model's
    answers are kept per chunk text (`kg_extractions`), so the new seed
    and the new rules are applied to them with no model call. A
    prefiltered chunk whose text the model has not read is counted and
    left: it needs `graph extract`, which does call the model.
    """
    settings = settings or get_settings()
    counts: dict[str, Any] = {"applied": 0, "not_read_by_the_model": 0, "facts": 0, "rejects": 0}
    with session_scope() as session:
        counts["model_edges_before"] = _model_edges(session)
        model = extract.model_name(settings)
        matcher = seed.Matcher(build.seed_entries(session))
        for chunk, _named in prefiltered(session, settings):
            cached = extract.cached(session, model, chunk.content_hash)
            if cached is None:
                counts["not_read_by_the_model"] += 1
                continue
            facts, rejects = extract.apply(session, chunk, cached, matcher)
            counts["applied"] += 1
            counts["facts"] += facts
            counts["rejects"] += rejects
        session.flush()
        counts["model_edges_after"] = _model_edges(session)
        counts["rejects_by_reason"] = dict(
            session.execute(
                select(m.KgReject.reason, func.count())
                .group_by(m.KgReject.reason)
                .order_by(func.count().desc())
            ).all()
        )
    return counts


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


# --- Entity resolution (point 5) -----------------------------------------------------------


def resolve_graph() -> dict[str, Any]:
    """Apply the three resolver rules to the whole graph (no model)."""
    with session_scope() as session:
        result = resolve.resolve_all(session)
        result["active_merges"] = dict(
            session.execute(
                select(m.KgMerge.rule, func.count())
                .where(m.KgMerge.active.is_(True))
                .group_by(m.KgMerge.rule)
            ).all()
        )
        return result


def unmerge(merge_id: int, *, redo: bool = False) -> dict[str, Any]:
    with session_scope() as session:
        merge = resolve.redo(session, merge_id) if redo else resolve.undo(session, merge_id)
        if merge is None:
            return {"merge": merge_id, "found": False}
        return {
            "merge": merge.id,
            "found": True,
            "rule": merge.rule,
            "kind": merge.kind,
            "active": merge.active,
            "undone_by": merge.undone_by,
        }


MERGES_HEAD = """# Check of the resolver's merges

The resolver joined nodes by three rules, with no model
(`crawler/graph/resolve.py`, decision D-111):

- `same_name`: two seed nodes of one type with the same name in the same
  place. The second is folded into the first.
- `same_listing`: two pages of one site that are one listing (Phase 1's
  variant group): its English and Arabic pages, or one reference under
  two addresses. Folded into the English page with the lowest id.
- `same_property`: listings of different sites in the same locality with
  the same property type, area and monthly price. They stay two nodes,
  joined by a `SAME_PROPERTY_AS` edge.

{total} merges are active: {by_rule}.
Groups of `same_property` left alone because one site had two listings
with the same values: {ambiguous}.

Below are {shown} of them. They were not picked by hand: every merge has
a hash of its rule and of the two nodes it joins, and these are the
first {shown} in the order of that hash. The rule was written down before
any merge was looked at.

For each, open the two links and put an `x` in one box: **right** if the
two are one thing, **wrong** if they are two. A merge marked wrong is
undone with `crawler graph unmerge <number>` and is never made again.

Marks so far: {right} right, {wrong} wrong, {unmarked} not marked.
"""

_MERGE_LINE = re.compile(r"^Check: \[([ x])\] right   \[([ x])\] wrong   Note:.*$")


def _merge_marks(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    marks: dict[str, str] = {}
    key = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            key = line[4:].strip()
        elif key and _MERGE_LINE.match(line):
            marks[key] = line
    return marks


def _describe_node(node: m.KgNode) -> list[str]:
    properties = node.properties or {}
    if node.type != "Listing":
        arabic = f" / {node.name_ar}" if node.name_ar else ""
        return [f"{node.type} `{node.key}`: {node.name}{arabic}"]
    price = ""
    if properties.get("price_amount") is not None:
        price = (
            f"{properties['price_amount']:g} {properties.get('price_currency') or ''} "
            f"per {properties.get('price_period') or '?'}"
        )
        if properties.get("price_monthly") is not None:
            price += f" ({properties['price_monthly']:g} a month)"
    facts = [
        properties.get("property_type") or "no type",
        f"{properties['area_m2']:g} m²" if properties.get("area_m2") is not None else "no area",
        f"{properties['bedrooms']} bedrooms" if properties.get("bedrooms") is not None else "",
        price or "no price",
        f"reference {properties['reference']}" if properties.get("reference") else "",
    ]
    return [
        f"{properties.get('site')} {node.key} ({properties.get('lang')}): "
        f"{remove_contacts(node.name)[0]}",
        "; ".join(fact for fact in facts if fact),
        f"<{properties.get('url')}>",
    ]


def merges_check(out: Path, count: int = 20) -> dict[str, Any]:
    """Write the check file: the first `count` active merges in hash order."""
    with session_scope() as session:
        merges = list(session.scalars(select(m.KgMerge).where(m.KgMerge.active.is_(True))))
        ids = [merge.kept_id for merge in merges] + [merge.merged_id for merge in merges]
        nodes = {
            node.id: node for node in session.scalars(select(m.KgNode).where(m.KgNode.id.in_(ids)))
        }
        places = dict(
            session.execute(
                text(
                    "SELECT l.document_id::text, concat_ws(', ', p.name_en, d.name_en) "
                    "FROM listings l JOIN places p ON p.id = l.place_id "
                    "LEFT JOIN places d ON d.id = p.parent_id"
                )
            ).all()
        )
        _, found = resolve.candidates(resolve.named_nodes(session), resolve.listing_rows(session))
        ordered = sorted(
            merges,
            key=lambda merge: resolve.check_order(
                merge.rule,
                f"{nodes[merge.kept_id].type}:{nodes[merge.kept_id].key}",
                f"{nodes[merge.merged_id].type}:{nodes[merge.merged_id].key}",
            ),
        )
        chosen = ordered[:count]
        by_rule = Counter(merge.rule for merge in merges)
        marks = _merge_marks(out)
        blank = "Check: [ ] right   [ ] wrong   Note:"
        body: list[str] = []
        right = wrong = 0
        for number, merge in enumerate(chosen, start=1):
            title = f"merge {merge.id}: {merge.rule}"
            line = marks.get(title, blank)
            match = _MERGE_LINE.match(line)
            right += bool(match and match.group(1) == "x")
            wrong += bool(match and match.group(2) == "x")
            body += [f"### {title}", "", f"{number} of {len(chosen)}. {merge.reason}", ""]
            for label, node_id in (("Kept", merge.kept_id), ("Joined to it", merge.merged_id)):
                node = nodes[node_id]
                lines = _describe_node(node)
                where = ""
                if node.type == "Listing" and node.key in places:
                    where = f" in {places[node.key]}"
                body.append(f"- **{label}:** {lines[0]}{where}")
                body += [f"  {extra}" for extra in lines[1:]]
            body += ["", line, ""]
        head = MERGES_HEAD.format(
            total=len(merges),
            by_rule=", ".join(f"{rule} {by_rule.get(rule, 0)}" for rule in resolve.RULES),
            ambiguous=found["same_property_ambiguous_groups"],
            shown=len(chosen),
            right=right,
            wrong=wrong,
            unmarked=len(chosen) - right - wrong,
        )
        shown_by_rule = dict(Counter(merge.rule for merge in chosen))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(head + "\n" + "\n".join(body), encoding="utf-8", newline="\n")
    return {
        "file": str(out),
        "active_merges": len(merges),
        "by_rule": dict(by_rule),
        "shown": len(chosen),
        "shown_by_rule": shown_by_rule,
    }


def link_layer(*, remove: bool = False) -> dict[str, Any]:
    """Build the optional link layer again, or take it out (P17, D-126)."""
    with session_scope() as session:
        if remove:
            return {"removed": links.remove(session)}
        return links.build(session)
