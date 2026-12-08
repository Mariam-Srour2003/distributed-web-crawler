"""Throwaway: bge-m3 through Ollama on the trial chunks.

1. The 200-chunk sample, in batches: seconds per chunk, then the estimate
   for every chunk of the 3,389 documents.
2. Every chunk embedded for real (checks the estimate), then 5 queries
   (2 in Arabic) and their nearest chunks.
"""

import json
import math
import sys
import time
from pathlib import Path

from chunks import all_chunks, embedding_sample

from crawler.models.providers.ollama import OllamaEmbeddingModel

BATCH = 16
QUERIES = [
    "furnished studio near LAU Byblos",
    "office space for rent in Badaro",
    "apartment with sea view and a generator in Jounieh",
    "شقة للإيجار في الأشرفية مع موقف سيارة",  # apartment for rent in Achrafieh with parking
    "مكتب للإيجار في جل الديب",  # office for rent in Jal El Dib
]


def run(model: OllamaEmbeddingModel, chunks: list[dict]) -> tuple[list[list[float]], float, int]:
    vectors: list[list[float]] = []
    tokens = 0
    started = time.perf_counter()
    for start in range(0, len(chunks), BATCH):
        result = model.embed([c["text"] for c in chunks[start : start + BATCH]])
        vectors += result.vectors
        tokens += result.usage.input_tokens
    return vectors, time.perf_counter() - started, tokens


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def main() -> None:
    folder = Path(sys.argv[1])
    base_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:11434"
    model = OllamaEmbeddingModel(base_url, "bge-m3")
    chunks = all_chunks(folder)
    sample = embedding_sample(chunks)
    model.embed(["warm-up"])  # loads the model; not timed

    report: dict = {"chunks_total": len(chunks), "batch": BATCH}
    _, seconds, tokens = run(model, sample)
    per_chunk = seconds / len(sample)
    report["sample"] = {
        "chunks": len(sample),
        "by_lang": {lang: sum(1 for c in sample if c["lang"] == lang) for lang in ("en", "ar")},
        "seconds": round(seconds, 2),
        "seconds_per_chunk": round(per_chunk, 4),
        "tokens": tokens,
        "estimate_all_chunks_seconds": round(per_chunk * len(chunks), 1),
    }
    for lang in ("en", "ar"):
        part = [c for c in sample if c["lang"] == lang]
        _, secs, toks = run(model, part)
        report["sample"][f"{lang}_seconds_per_chunk"] = round(secs / len(part), 4)
        report["sample"][f"{lang}_tokens_per_chunk"] = round(toks / len(part), 1)
    print(json.dumps(report["sample"], indent=1), flush=True)

    vectors, seconds, tokens = run(model, chunks)
    report["all"] = {"chunks": len(chunks), "seconds": round(seconds, 1), "tokens": tokens}
    print(json.dumps(report["all"]), flush=True)

    report["queries"] = []
    for query in QUERIES:
        q = model.embed([query]).vectors[0]
        scored = sorted(
            ((cosine(q, v), c) for v, c in zip(vectors, chunks, strict=True)),
            key=lambda pair: -pair[0],
        )[:5]
        report["queries"].append(
            {
                "query": query,
                "nearest": [
                    {
                        "score": round(score, 4),
                        "chunk": c["chunk_id"],
                        "site": c["site"],
                        "lang": c["lang"],
                        "title": c["text"].split("\n", 1)[0][:100],
                    }
                    for score, c in scored
                ],
            }
        )
    (folder / "embed_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("written", folder / "embed_report.json")


if __name__ == "__main__":
    main()
