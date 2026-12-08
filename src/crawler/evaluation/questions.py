"""The 30 evaluation questions (`eval/questions.json`) and their check.

Each question names the documents that hold its expected answer and the
exact passages in them. `prepare` reads those documents from the
database, checks that every passage is in the current version's text,
fills in the url and the property (variant group) of each source, and
writes the file Mariam checks the questions with.
"""

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from crawler.core import models as m

CATEGORIES = ("single_fact", "multi_source", "multi_hop", "listing", "unanswerable")
CATEGORY_NAMES = {
    "single_fact": "Single fact",
    "multi_source": "Multi-source",
    "multi_hop": "Multi-hop",
    "listing": "Listing",
    "unanswerable": "Unanswerable",
}
# Direction marks that pages put around numbers; they are not text.
_MARKS = re.compile("[‎‏‪-‮⁦-⁩]")
_SPACES = re.compile(r"\s+")


def normalize(text: str) -> str:
    """Text as compared with a passage: NFC, no direction marks, single spaces."""
    text = _MARKS.sub("", unicodedata.normalize("NFC", text))
    return _SPACES.sub(" ", text).strip()


@dataclass
class Source:
    document_id: int
    passages: list[str]
    url: str | None = None
    site_key: str | None = None
    property: str | None = None


@dataclass
class Question:
    id: str
    category: str
    lang: str
    question: str
    expected: str
    refuse: bool
    sources: list[Source] = field(default_factory=list)
    note: str | None = None

    @property
    def text_hash(self) -> str:
        """What a stored answer was asked with; a changed question is asked again."""
        return hashlib.sha256(self.question.encode("utf-8")).hexdigest()[:16]

    @property
    def expected_properties(self) -> list[str]:
        """The properties that hold the answer, each once, in the file's order."""
        seen: list[str] = []
        for source in self.sources:
            key = source.property or f"doc:{source.document_id}"
            if key not in seen:
                seen.append(key)
        return seen


def from_dict(item: dict[str, Any]) -> Question:
    return Question(
        id=item["id"],
        category=item["category"],
        lang=item["lang"],
        question=item["question"],
        expected=item["expected"],
        refuse=bool(item.get("refuse", False)),
        sources=[Source(**source) for source in item.get("sources", [])],
        note=item.get("note"),
    )


def load(path: Path) -> tuple[dict[str, Any], list[Question]]:
    """The file's header and its questions; the file is checked for mistakes."""
    data = json.loads(path.read_text(encoding="utf-8"))
    questions = [from_dict(item) for item in data["questions"]]
    problems = validate(questions)
    if problems:
        raise ValueError("eval questions: " + "; ".join(problems))
    return data, questions


def validate(questions: list[Question]) -> list[str]:
    problems = []
    ids = [q.id for q in questions]
    if len(set(ids)) != len(ids):
        problems.append("two questions have the same id")
    for q in questions:
        if q.category not in CATEGORIES:
            problems.append(f"{q.id}: unknown category {q.category!r}")
        if q.lang not in ("en", "ar"):
            problems.append(f"{q.id}: unknown language {q.lang!r}")
        if q.refuse != (q.category == "unanswerable"):
            problems.append(f"{q.id}: only unanswerable questions are refused")
        if not q.refuse and not q.sources:
            problems.append(f"{q.id}: an answerable question needs its sources")
        if any(not source.passages for source in q.sources):
            problems.append(f"{q.id}: every source needs at least one passage")
    return problems


def save(path: Path, header: dict[str, Any], questions: list[Question]) -> None:
    items = []
    for q in questions:
        item: dict[str, Any] = {
            "id": q.id,
            "category": q.category,
            "lang": q.lang,
            "question": q.question,
            "expected": q.expected,
            "refuse": q.refuse,
            "sources": [
                {
                    "document_id": s.document_id,
                    "url": s.url,
                    "site_key": s.site_key,
                    "property": s.property,
                    "passages": s.passages,
                }
                for s in q.sources
            ],
        }
        if q.note:
            item["note"] = q.note
        items.append(item)
    data = {**header, "questions": items}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def current_texts(session: Session, document_ids: list[int]) -> dict[int, dict[str, Any]]:
    """document id -> url, site, property and the current version's text."""
    rows = session.execute(
        select(
            m.Document.id,
            m.Document.url,
            m.Document.site_key,
            m.Document.variant_group,
            m.DocumentVersion.text,
        )
        .join(
            m.DocumentVersion,
            (m.DocumentVersion.document_id == m.Document.id)
            & (m.DocumentVersion.version == m.Document.current_version),
        )
        .where(m.Document.id.in_(document_ids))
    ).all()
    return {
        row.id: {
            "url": row.url,
            "site_key": row.site_key,
            "property": row.variant_group or f"doc:{row.id}",
            "text": row.text,
        }
        for row in rows
    }


def prepare(session: Session, questions: list[Question]) -> list[str]:
    """Fill url and property of every source; return the passages not found."""
    ids = sorted({s.document_id for q in questions for s in q.sources})
    texts = current_texts(session, ids)
    missing = []
    for q in questions:
        for source in q.sources:
            found = texts.get(source.document_id)
            if found is None:
                missing.append(f"{q.id}: document {source.document_id} is not in the database")
                continue
            source.url = found["url"]
            source.site_key = found["site_key"]
            source.property = found["property"]
            body = normalize(found["text"])
            for passage in source.passages:
                if normalize(passage) not in body:
                    missing.append(f"{q.id}: document {source.document_id}: {passage!r}")
    return missing


def check_file(questions: list[Question]) -> str:
    """The Markdown file Mariam marks each question in (right, wrong or to fix)."""
    lines = [
        "# The 30 evaluation questions: Mariam's check",
        "",
        "For each question: read the question and the expected answer, then the",
        "passages quoted from the listing (they were checked against the stored",
        "text by `crawler eval prepare`; the link opens the page on the site).",
        "Put an `x` in one box. For **fix**, write what should change on the line",
        "below it. Unanswerable questions have no source: check that the",
        "listings really do not hold the answer.",
        "",
        "Recall@5 counts a source as found when its property (the same listing",
        "on another page or in the other language) is in the top 5 retrieved.",
        "",
    ]
    for category in CATEGORIES:
        group = [q for q in questions if q.category == category]
        if not group:
            continue
        lines += [f"## {CATEGORY_NAMES[category]} ({len(group)})", ""]
        for q in group:
            lines += [
                f"### {q.id} ({q.lang})",
                "",
                f"**Question:** {q.question}",
                "",
                f"**Expected answer:** {q.expected}",
                "",
            ]
            if q.note:
                lines += [f"*Note:* {q.note}", ""]
            for source in q.sources:
                lines.append(f"- Document {source.document_id} ({source.site_key}): <{source.url}>")
                lines += [f"  > {passage}" for passage in source.passages]
            if q.sources:
                lines.append("")
            lines += [
                "Mark: [ ] right   [ ] wrong   [ ] fix",
                "",
                "Fix: ",
                "",
            ]
    return "\n".join(lines)


MARK = re.compile(r"^Mark:\s*\[(.)\]\s*right\s*\[(.)\]\s*wrong\s*\[(.)\]\s*fix", re.MULTILINE)
HEADING = re.compile(r"^### (\w+) ", re.MULTILINE)


def read_marks(text: str) -> dict[str, str | None]:
    """question id -> "right", "wrong", "fix" or None (not marked yet)."""
    marks: dict[str, str | None] = {}
    headings = list(HEADING.finditer(text))
    for index, heading in enumerate(headings):
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        found = MARK.search(text, heading.end(), end)
        if found is None:
            marks[heading.group(1)] = None
            continue
        boxes = [box.strip().lower() == "x" for box in found.groups()]
        chosen = [
            name for name, ticked in zip(("right", "wrong", "fix"), boxes, strict=True) if ticked
        ]
        marks[heading.group(1)] = chosen[0] if len(chosen) == 1 else None
    return marks
