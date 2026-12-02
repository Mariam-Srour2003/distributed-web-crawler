"""The sample export of the deliverables (data model, section 11).

What it writes, into one directory:

- `documents-<site>.jsonl`: the current version of the newest listings of
  each site, one cleaned document per line;
- `versions.jsonl`: every version of the documents that have more than
  one, oldest first, so that the version history can be read;
- `manifest.json`: when, from which data, how many, and the checks made.

What it never writes: raw HTML, links, fetch records, or anything that
holds a contact detail. Every text of every exported record is checked
with the contact rules before the files are written; if one is found,
nothing is written and the export fails (decision D-064).
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.contacts import find_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.core.sites import load_sites

# Values that are not text of a website: a hash or a time can look like a number.
NOT_TEXT = frozenset(
    {"content_hash", "crawl_time", "url", "extractor_version", "id", "document_id"}
)


class ExportError(Exception):
    """The export was refused; nothing was written."""


def _strings(value: Any, key: str | None = None) -> list[str]:
    """Every string of a record that comes from a website."""
    if key in NOT_TEXT:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [found for item in value for found in _strings(item)]
    if isinstance(value, dict):
        return [found for name, item in value.items() for found in _strings(item, name)]
    return []


def contacts_in(record: dict[str, Any]) -> list[str]:
    """The contact details found in a record's texts, as written."""
    found = []
    for string in _strings(record):
        found.extend(string[start:end] for start, end, _ in find_contacts(string))
    return found


def _record(document: m.Document, version: m.DocumentVersion, place: dict | None) -> dict:
    """One cleaned document as the brief describes it."""
    return {
        "id": document.id,
        "url": document.url,
        "site": document.site_key,
        "lang": version.lang,
        "title": version.title,
        "blocks": version.blocks,
        "content_hash": version.content_hash,
        "crawl_time": version.created_at.isoformat(),
        "version": version.version,
        "change_source": version.change_source,
        "extractor_version": version.extractor_version,
        "fields": version.fields,
        "field_sources": version.field_sources,
        "place": place,
    }


def _places(session: Session, document_ids: list[int]) -> dict[int, dict]:
    rows = session.execute(
        text(
            """
            SELECT l.document_id, p.level, p.name_en, p.name_ar,
                   p1.name_en AS parent_en, p2.name_en AS grandparent_en
            FROM listings l
            JOIN places p ON p.id = l.place_id
            LEFT JOIN places p1 ON p1.id = p.parent_id
            LEFT JOIN places p2 ON p2.id = p1.parent_id
            WHERE l.document_id = ANY(:ids)
            """
        ),
        {"ids": document_ids},
    ).mappings()
    places = {}
    for row in rows:
        chain = [row["name_en"], row["parent_en"], row["grandparent_en"]]
        places[row["document_id"]] = {
            "level": row["level"],
            "name_en": row["name_en"],
            "name_ar": row["name_ar"],
            "path": " > ".join(name for name in reversed(chain) if name),
        }
    return places


def build_export(per_site: int, sites: list[str] | None = None) -> dict[str, list[dict]]:
    """The records of the export, by file name. Reads only; writes nothing."""
    configured = load_sites(get_settings().sites_file).sites
    keys = sites or sorted(key for key, site in configured.items() if not site.test)
    files: dict[str, list[dict]] = {}
    with session_scope() as session:
        for key in keys:
            current = session.execute(
                select(m.Document, m.DocumentVersion)
                .join(
                    m.DocumentVersion,
                    (m.DocumentVersion.document_id == m.Document.id)
                    & (m.DocumentVersion.version == m.Document.current_version),
                )
                .join(m.Page, m.Page.id == m.Document.page_id)
                .where(m.Document.site_key == key, m.Page.state != "removed")
                .order_by(m.DocumentVersion.created_at.desc(), m.Document.id.desc())
                .limit(per_site)
            ).all()
            places = _places(session, [document.id for document, _ in current])
            files[f"documents-{key}.jsonl"] = [
                _record(document, version, places.get(document.id)) for document, version in current
            ]

        # Every version of every document that has more than one.
        history = session.execute(
            select(m.Document, m.DocumentVersion)
            .join(m.DocumentVersion, m.DocumentVersion.document_id == m.Document.id)
            .where(m.Document.site_key.in_(keys), m.Document.current_version > 1)
            .order_by(m.Document.id, m.DocumentVersion.version)
        ).all()
        places = _places(session, sorted({document.id for document, _ in history}))
        files["versions.jsonl"] = [
            _record(document, version, places.get(document.id)) for document, version in history
        ]
    return files


def write_export(
    directory: str | Path, per_site: int = 100, sites: list[str] | None = None
) -> dict[str, Any]:
    """Build the export, check it for contact details, then write it."""
    files = build_export(per_site, sites)
    found = {
        name: [detail for record in records for detail in contacts_in(record)]
        for name, records in files.items()
    }
    found = {name: details for name, details in found.items() if details}
    if found:
        counts = ", ".join(f"{name}: {len(details)}" for name, details in found.items())
        raise ExportError(f"contact details found, nothing written ({counts})")

    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    for name, records in files.items():
        with (target / name).open("w", encoding="utf-8", newline="\n") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")

    manifest = {
        "exported_at": datetime.now(UTC).isoformat(),
        "per_site": per_site,
        "files": {name: len(records) for name, records in files.items()},
        "documents_with_history": len({record["id"] for record in files.get("versions.jsonl", [])}),
        "checks": {
            "contact_details_found": 0,
            "texts_checked": sum(
                len(_strings(record)) for records in files.values() for record in records
            ),
            "raw_html_included": False,
        },
        "format": (
            "JSON Lines, one cleaned document per line: id, url, site, lang, title, "
            "blocks, content_hash, crawl_time, version, change_source, "
            "extractor_version, fields, field_sources, place."
        ),
    }
    (target / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest
