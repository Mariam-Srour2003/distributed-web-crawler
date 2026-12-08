"""Structure-aware chunking of a document version (Phase 2, brief A1).

A version's `blocks` (headings, paragraphs, lists, tables, in reading
order) become chunks:

- the **heading path** of each chunk is worked out from the heading
  levels ("Description > Features");
- a **table is never cut**: it goes whole into one chunk, even when it
  is longer than the setting allows (our tables have at most 8 rows);
- a new section starts a new chunk once the current one holds a third
  of the allowed size, so small sections of one listing stay together;
- a paragraph longer than the setting is cut at line ends, then at
  sentence ends, then, as a last resort, at the size;
- the site's **boilerplate** paragraphs are left out (decision D-081).

Every chunk's text starts with the document title and the heading path,
so a chunk read alone still says what it is about. Its hash is taken
over that text: the cache key of its embedding.

Two settings are built for every document, so that the evaluation (P15)
can compare them: `large` (up to 1,200 characters) and `small` (up to
400). Only the size differs.
"""

import hashlib
import re
from dataclasses import dataclass
from typing import Any

SENTENCE_END = re.compile(r"(?<=[.!?؟])\s+")


@dataclass(frozen=True)
class ChunkSetting:
    name: str
    max_chars: int


SETTINGS: dict[str, ChunkSetting] = {
    "large": ChunkSetting("large", 1200),
    "small": ChunkSetting("small", 400),
}


@dataclass(frozen=True)
class ChunkPiece:
    position: int
    heading_path: str
    first_block: int
    last_block: int
    text: str
    content_hash: str


def render_block(block: dict[str, Any], boilerplate: list[re.Pattern[str]]) -> str:
    """The text of one non-heading block, without boilerplate."""
    kind = block.get("type")
    if kind == "paragraph":
        text = (block.get("text") or "").strip()
        return "" if is_boilerplate(text, boilerplate) else text
    if kind == "list":
        items = [str(item).strip() for item in block.get("items") or []]
        kept = [item for item in items if item and not is_boilerplate(item, boilerplate)]
        return "\n".join(f"- {item}" for item in kept)
    if kind == "table":
        lines = []
        if block.get("caption"):
            lines.append(f"{block['caption']}:")
        for row in block.get("rows") or []:
            cells = [str(cell).strip() for cell in row if str(cell).strip()]
            if cells:
                lines.append(": ".join(cells) if len(cells) == 2 else " | ".join(cells))
        return "\n".join(lines)
    return ""


def is_boilerplate(text: str, boilerplate: list[re.Pattern[str]]) -> bool:
    return any(pattern.search(text) for pattern in boilerplate)


def split_long(text: str, max_chars: int) -> list[str]:
    """Cut a paragraph that does not fit: line ends, sentence ends, then size."""
    if len(text) <= max_chars:
        return [text]
    for separator in ("\n", None):
        parts = text.split("\n") if separator else SENTENCE_END.split(text)
        if len(parts) > 1:
            pieces: list[str] = []
            current = ""
            for part in parts:
                joined = f"{current}{separator or ' '}{part}" if current else part
                if len(joined) <= max_chars:
                    current = joined
                    continue
                if current:
                    pieces.append(current)
                current = part
            if current:
                pieces.append(current)
            if all(len(piece) <= max_chars for piece in pieces):
                return [piece.strip() for piece in pieces if piece.strip()]
            # A line still too long: cut that line further.
            return [p for piece in pieces for p in split_long(piece, max_chars)]
    return [text[i : i + max_chars] for i in range(0, len(text), max_chars)]


def chunk_version(
    title: str,
    blocks: list[dict[str, Any]],
    setting: ChunkSetting,
    boilerplate: list[str] | None = None,
) -> list[ChunkPiece]:
    patterns = [re.compile(rule) for rule in boilerplate or []]
    path: list[tuple[int, str]] = []
    # (heading path, first block, last block, text) of each unit to place.
    chunks: list[tuple[str, int, int, list[str]]] = []
    current: list[str] = []
    current_path = ""
    first = last = 0
    size = 0

    def flush() -> None:
        nonlocal current, size
        if current:
            chunks.append((current_path, first, last, current))
        current, size = [], 0

    for index, block in enumerate(blocks):
        if block.get("type") == "heading":
            level = int(block.get("level") or 2)
            text = (block.get("text") or "").strip()
            path = [(lvl, txt) for lvl, txt in path if lvl < level] + [(level, text)]
            # A new section: a new chunk, unless the current one is small.
            # Then the heading goes into the text, so that the chunk still
            # says where its second section starts.
            if size >= setting.max_chars // 3:
                flush()
            elif current and text:
                current.append(text)
                size += len(text) + 1
            continue
        text = render_block(block, patterns)
        if not text:
            continue
        heading = " > ".join(txt for lvl, txt in path if lvl > 1 and txt and txt != title)
        units = [text] if block.get("type") == "table" else split_long(text, setting.max_chars)
        for unit in units:
            if current and size + len(unit) + 1 > setting.max_chars:
                flush()
            if not current:
                current_path, first = heading, index
            current.append(unit)
            last = index
            size += len(unit) + 1
    flush()

    pieces = []
    for position, (heading, first_block, last_block, parts) in enumerate(chunks):
        head = f"{title}\n{heading}" if heading else title
        text = f"{head}\n\n" + "\n".join(parts)
        pieces.append(
            ChunkPiece(
                position=position,
                heading_path=heading,
                first_block=first_block,
                last_block=last_block,
                text=text,
                content_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            )
        )
    return pieces
