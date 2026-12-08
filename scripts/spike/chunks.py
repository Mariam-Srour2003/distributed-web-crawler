"""Throwaway trial chunker and the samples of the P12 spike.

P13 writes the real chunker. This one follows the plan: blocks in reading
order, the heading path kept, the per-site boilerplate dropped (decision
D-082), chunks cut at block boundaries.
"""

import json
import random
import re
import sys
from pathlib import Path

MAX_CHARS = 1200

# Paragraphs repeated on hundreds of pages (plan, section 0).
BOILERPLATE = {
    "isold": [
        r"^For more info, kindly contact us",
        r"^I SOLD is a member of the Real Estate Syndicate",
        r"^Brokerage fees:",
        r"^I SOLD \(Lebanon\), Zalka Highway",
        r"^This property consists of the below:$",
    ],
    "confidence": [r"^No amenities listed\.$"],
    "pbm": [r"^Rental >"],
}


def load(folder: Path, name: str) -> list[dict]:
    with (folder / name).open(encoding="utf-8") as lines:
        return [json.loads(line) for line in lines if line.strip()]


def _is_boilerplate(site: str, text: str) -> bool:
    return any(re.search(pattern, text.strip()) for pattern in BOILERPLATE.get(site, []))


def _render(block: dict) -> str:
    kind = block["type"]
    if kind in ("paragraph", "heading"):
        return block.get("text", "").strip()
    if kind == "list":
        return "\n".join(f"- {item}" for item in block.get("items", []))
    if kind == "table":
        rows = [": ".join(str(cell) for cell in row if cell) for row in block.get("rows", [])]
        caption = block.get("caption")
        return "\n".join(([f"{caption}:"] if caption else []) + rows)
    return ""


def chunk_document(doc: dict, max_chars: int = MAX_CHARS) -> list[dict]:
    """One document -> chunks, each prefixed with the title and the heading path."""
    path: list[tuple[int, str]] = []
    pieces: list[tuple[str, str]] = []  # (heading path, text)
    for block in doc["blocks"]:
        if block["type"] == "heading":
            level = block.get("level", 2)
            path = [(lvl, txt) for lvl, txt in path if lvl < level] + [(level, block["text"])]
            continue
        text = _render(block)
        if not text or _is_boilerplate(doc["site"], text):
            continue
        heading = " > ".join(txt for lvl, txt in path if lvl > 1)
        # A paragraph longer than a chunk is cut at line ends.
        while len(text) > max_chars:
            cut = text.rfind("\n", 0, max_chars)
            cut = cut if cut > max_chars // 3 else max_chars
            pieces.append((heading, text[:cut].strip()))
            text = text[cut:].strip()
        pieces.append((heading, text))

    chunks: list[dict] = []
    current: list[str] = []
    current_heading = None
    size = 0

    def flush() -> None:
        if current:
            head = doc["title"] + (f"\nSection: {current_heading}" if current_heading else "")
            chunks.append(
                {
                    "chunk_id": f"{doc['id']}:{len(chunks)}",
                    "doc_id": doc["id"],
                    "site": doc["site"],
                    "lang": doc["lang"],
                    "text": head + "\n\n" + "\n".join(current),
                }
            )

    for heading, text in pieces:
        # Small sections of one listing stay together until the chunk is full.
        if current and size + len(text) > max_chars:
            flush()
            current, size = [], 0
        if not current:
            current_heading = heading
        current.append(text)
        size += len(text) + 1
    flush()
    return chunks


def all_chunks(folder: Path) -> list[dict]:
    return [chunk for doc in load(folder, "docs.jsonl") for chunk in chunk_document(doc)]


def embedding_sample(chunks: list[dict], size: int = 200, seed: int = 12) -> list[dict]:
    """About 200 chunks: every site, English and Arabic."""
    rng = random.Random(seed)
    quota = {("isold", "en"): 55, ("confidence", "en"): 65, ("pbm", "en"): 45, ("pbm", "ar"): 35}
    sample = []
    for (site, lang), count in quota.items():
        pool = [c for c in chunks if c["site"] == site and c["lang"] == lang]
        sample += rng.sample(pool, count)
    assert len(sample) == size
    return sample


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    chunks = all_chunks(folder)
    docs = load(folder, "docs.jsonl")
    lengths = sorted(len(c["text"]) for c in chunks)
    print(f"documents {len(docs)}, chunks {len(chunks)}")
    print(f"chunk chars median {lengths[len(lengths) // 2]}, max {lengths[-1]}")
    for site in ("isold", "confidence", "pbm"):
        n = sum(1 for c in chunks if c["site"] == site)
        print(f"  {site}: {n} chunks")
    print(f"total chars {sum(lengths)}")
