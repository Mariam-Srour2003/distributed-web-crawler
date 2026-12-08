"""Throwaway: the draft ontology (plan, section 6) with qwen3:8b on 50 chunks.

Writes one JSON line per chunk (output, validation, tokens, seconds).
Resumable: chunks already in the output are skipped. The P16 extraction
job replaces all of this.
"""

import json
import random
import re
import sys
import time
from pathlib import Path

from chunks import all_chunks, load

from crawler.models.providers.ollama import OllamaLanguageModel

PROMPT_VERSION = "spike-v1"
NODE_TYPES = ["Landmark", "Project", "Amenity", "Place"]
LANDMARK_KINDS = [
    "university", "hospital", "school", "mall", "beach", "junction", "highway",
    "church", "mosque", "hotel", "stadium", "other",
]  # fmt: skip
AMENITIES = [
    "swimming pool", "gym", "generator", "24/7 electricity", "solar power", "elevator",
    "parking", "sea view", "mountain view", "city view", "garden", "terrace", "balcony",
    "air conditioning", "central heating", "fireplace", "furnished", "security",
    "concierge", "storage room", "maid's room", "playground", "water well", "jacuzzi",
    "sauna", "chalet", "pets allowed",
]  # fmt: skip
# Which node types each edge links: (source, target). "listing" is the
# listing the chunk belongs to.
EDGE_TYPES = {
    "NEAR": ("listing", "Landmark"),
    "LANDMARK_IN": ("Landmark", "Place"),
    "IN_PROJECT": ("listing", "Project"),
    "PROJECT_IN": ("Project", "Place"),
    "HAS_AMENITY": ("listing", "Amenity"),
    "LOCATED_IN": ("listing", "Place"),
}

SYSTEM = f"""You extract a small knowledge graph from one chunk of a rental listing in Lebanon.
The listing itself is the node with id "listing"; do not add it to "entities".

Entity types:
- Landmark: a named place people know, near the property. kind is one of {", ".join(LANDMARK_KINDS)}.
- Project: a named building, tower, residence or complex the property is in.
- Amenity: a feature of the property, named with one of: {", ".join(AMENITIES)}.
- Place: a named village, town, neighbourhood, district or region of Lebanon.

Edge types (source -> target):
- NEAR: listing -> Landmark. "distance" is the distance as written ("5 minutes", "walking distance"), or null.
- LANDMARK_IN: Landmark -> Place, where the landmark is.
- IN_PROJECT: listing -> Project.
- PROJECT_IN: Project -> Place.
- HAS_AMENITY: listing -> Amenity.
- LOCATED_IN: listing -> Place, the most precise place of the property.

Rules:
- Only what the chunk says. No guessing, no general knowledge.
- Names as written in the chunk; for Arabic text, keep the Arabic name.
- "evidence" is a short exact quote from the chunk that supports the entity or edge.
- Never extract people, phone numbers, e-mails, agencies, prices or sizes.
- Each entity once; ids e1, e2, ... and every edge uses these ids or "listing".
- If the chunk names nothing of these types, return empty lists."""

SCHEMA = {
    "type": "object",
    "required": ["entities", "edges"],
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id", "type", "name", "evidence"],
                "properties": {
                    "id": {"type": "string"},
                    "type": {"type": "string", "enum": NODE_TYPES},
                    "name": {"type": "string"},
                    "kind": {"type": ["string", "null"]},
                    "evidence": {"type": "string"},
                },
            },
        },
        "edges": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["type", "source", "target", "evidence"],
                "properties": {
                    "type": {"type": "string", "enum": list(EDGE_TYPES)},
                    "source": {"type": "string"},
                    "target": {"type": "string"},
                    "distance": {"type": ["string", "null"]},
                    "evidence": {"type": "string"},
                },
            },
        },
    },
}

LANDMARK_WORDS = re.compile(
    r"\bLAU\b|\bAUB\b|\bABC\b|hospital|universit|school|\bmall\b|مستشفى|جامعة|مدرسة",
    re.IGNORECASE,
)
# The listings of the plan's section 6, chain 1 (LAU) and chains 2 and 3.
LAU_JBEIL = [4967, 4755, 4965, 4250, 212, 191, 753, 10364, 2192]
LAU_BEIRUT = [4304, 4310, 13073, 1004, 4488]
DIYA = 1071
BADARO_PAIR = [1594, 1488]


def pick(folder: Path, size: int = 50, seed: int = 12) -> list[dict]:
    """50 chunks: the landmark pages of section 6, DIYA, the Badaro pair,
    other landmark words, Arabic pages, and random chunks of every site."""
    rng = random.Random(seed)
    chunks = all_chunks(folder)
    by_doc: dict[int, list[dict]] = {}
    for c in chunks:
        by_doc.setdefault(c["doc_id"], []).append(c)

    def best(doc_id: int, pattern: str) -> dict:
        found = [c for c in by_doc[doc_id] if re.search(pattern, c["text"])]
        return found[0] if found else by_doc[doc_id][0]

    chosen = [best(d, r"\bLAU\b|Lebanese American") for d in LAU_JBEIL + LAU_BEIRUT]
    chosen.append(best(DIYA, r"DIYA|Diya"))
    chosen += [best(d, r"Badaro") for d in BADARO_PAIR]
    taken_docs = {c["doc_id"] for c in chosen}

    def add(pool: list[dict], count: int) -> None:
        pool = [c for c in pool if c["doc_id"] not in taken_docs]
        for c in rng.sample(pool, count):
            chosen.append(c)
            taken_docs.add(c["doc_id"])

    add([c for c in chunks if LANDMARK_WORDS.search(c["text"]) and c["lang"] == "en"], 8)
    add([c for c in chunks if c["lang"] == "ar"], 8)
    for site, count in (("isold", 5), ("confidence", 5), ("pbm", 7)):
        add([c for c in chunks if c["site"] == site and c["lang"] == "en"], count)
    assert len(chosen) == size, len(chosen)
    return chosen


def _squash(text: str) -> str:
    return " ".join(text.split()).lower()


def validate(output: dict | None, chunk_text: str) -> dict:
    """The rules a P16 job would apply before writing anything to the graph."""
    if output is None:
        return {"json_valid": False}
    entities = output.get("entities")
    edges = output.get("edges")
    if not isinstance(entities, list) or not isinstance(edges, list):
        return {"json_valid": False}
    text = _squash(chunk_text)
    types = {"listing": "listing"}
    problems: list[str] = []
    ok_entities = 0
    for e in entities:
        if e.get("id") in types:
            problems.append(f"duplicate id {e.get('id')}")
            continue
        types[e.get("id")] = e.get("type")
        if not e.get("name") or _squash(e.get("evidence", "")) not in text:
            problems.append(f"entity evidence not in chunk: {e.get('name')!r}")
        elif e.get("type") == "Amenity" and e.get("name", "").lower() not in AMENITIES:
            problems.append(f"amenity not in vocabulary: {e.get('name')!r}")
        else:
            ok_entities += 1
    ok_edges = 0
    for edge in edges:
        want = EDGE_TYPES.get(edge.get("type"))
        got = (types.get(edge.get("source")), types.get(edge.get("target")))
        if want is None or got != want:
            problems.append(f"edge {edge.get('type')} {got[0]}->{got[1]}")
        elif _squash(edge.get("evidence", "")) not in text:
            problems.append(f"edge evidence not in chunk: {edge.get('type')}")
        else:
            ok_edges += 1
    return {
        "json_valid": True,
        "entities": len(entities),
        "entities_ok": ok_entities,
        "edges": len(edges),
        "edges_ok": ok_edges,
        "problems": problems,
    }


def main() -> None:
    folder = Path(sys.argv[1])
    base_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:11434"
    out_path = folder / "extract_results.jsonl"
    done = set()
    if out_path.exists():
        done = {json.loads(line)["chunk_id"] for line in out_path.open(encoding="utf-8")}
    docs = {d["id"]: d for d in load(folder, "docs.jsonl")}
    model = OllamaLanguageModel(base_url, "qwen3:8b", context_tokens=4096)
    model.complete("Say OK.", "OK?", max_tokens=4)  # loads the model; not timed
    sample = pick(folder)
    (folder / "extract_sample.json").write_text(
        json.dumps([c["chunk_id"] for c in sample]), encoding="utf-8"
    )
    with out_path.open("a", encoding="utf-8") as out:
        for i, chunk in enumerate(sample, 1):
            if chunk["chunk_id"] in done:
                continue
            doc = docs[chunk["doc_id"]]
            prompt = f"Site: {doc['site']}\nChunk:\n{chunk['text']}"
            started = time.perf_counter()
            answer = model.complete(SYSTEM, prompt, schema=SCHEMA, max_tokens=1500)
            wall = time.perf_counter() - started
            row = {
                "chunk_id": chunk["chunk_id"],
                "doc_id": chunk["doc_id"],
                "site": chunk["site"],
                "lang": chunk["lang"],
                "prompt_version": PROMPT_VERSION,
                "chunk_chars": len(chunk["text"]),
                "system": SYSTEM,
                "prompt": prompt,
                "input_tokens": answer.usage.input_tokens,
                "output_tokens": answer.usage.output_tokens,
                "seconds": round(wall, 2),
                "raw": answer.text,
                "output": answer.data,
                "check": validate(answer.data, chunk["text"]),
            }
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            check = row["check"]
            print(
                f"{i:2}/50 {chunk['chunk_id']:>9} {chunk['site']:10} {chunk['lang']} "
                f"{wall:6.1f}s in={row['input_tokens']} out={row['output_tokens']} "
                f"json={check.get('json_valid')} "
                f"edges={check.get('edges_ok')}/{check.get('edges')}",
                flush=True,
            )


if __name__ == "__main__":
    main()
