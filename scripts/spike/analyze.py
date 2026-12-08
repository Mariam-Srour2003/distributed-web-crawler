"""Throwaway: the numbers of the extraction trial, and the hosted-model cost.

Reads extract_results.jsonl and prints: valid JSON rate, entities and edges
per chunk (as returned and after validation), seconds and tokens per chunk,
the estimate for every chunk, the mistakes by kind, and what the same
tokens would cost with Claude Haiku 5.5.
"""

import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

from chunks import all_chunks
from extract_trial import AMENITIES, EDGE_TYPES

# Claude Haiku 5.5, USD per million tokens, prompts up to 100,000 tokens.
# https://platform.claude.com/docs/en/about-claude/pricing, read 2026-12-08.
HAIKU_IN, HAIKU_OUT = 0.10, 0.50
HAIKU_BATCH_IN, HAIKU_BATCH_OUT = 0.05, 0.25


def loose(text: str) -> str:
    """Case, spaces and punctuation ignored: "BLAT,JBEIL" == "Blat, Jbeil"."""
    return re.sub(r"[\W_]+", "", text.lower())


def revalidate(row: dict) -> dict:
    """The trial's rules, with evidence compared loosely and amenity names
    matched without case. This is what P16's validator would do."""
    out = row["output"]
    if out is None:
        return {"json_valid": False}
    chunk = loose(row["prompt"])
    types = {"listing": "listing"}
    kinds: Counter = Counter()
    ok_entities, ok_edges = 0, 0
    seen_names: set = set()
    for e in out["entities"]:
        if e["id"] in types:
            kinds["duplicate id"] += 1
            continue
        types[e["id"]] = e["type"]
        key = (e["type"], loose(e["name"]))
        if key in seen_names:
            kinds["same entity twice"] += 1
            continue
        seen_names.add(key)
        if loose(e.get("evidence", "")) not in chunk:
            kinds["evidence not in the chunk"] += 1
        elif e["type"] == "Amenity" and e["name"].lower() not in AMENITIES:
            kinds["amenity outside the vocabulary"] += 1
        elif loose(e["name"]) not in chunk and e["type"] != "Amenity":
            kinds["name not in the chunk"] += 1
        else:
            ok_entities += 1
    for edge in out["edges"]:
        want = EDGE_TYPES[edge["type"]]
        got = (types.get(edge["source"]), types.get(edge["target"]))
        if got != want:
            kinds[f"wrong endpoints ({edge['type']} {got[0]}->{got[1]})"] += 1
        elif loose(edge.get("evidence", "")) not in chunk:
            kinds["edge evidence not in the chunk"] += 1
        else:
            ok_edges += 1
    return {
        "json_valid": True,
        "entities": len(out["entities"]),
        "entities_ok": ok_entities,
        "edges": len(out["edges"]),
        "edges_ok": ok_edges,
        "mistakes": kinds,
    }


def main() -> None:
    folder = Path(sys.argv[1])
    rows = [json.loads(line) for line in (folder / "extract_results.jsonl").open(encoding="utf-8")]
    total_chunks = len(all_chunks(folder))
    checks = [revalidate(r) for r in rows]
    valid = [c for c in checks if c["json_valid"]]
    secs = [r["seconds"] for r in rows]
    tin = [r["input_tokens"] for r in rows]
    tout = [r["output_tokens"] for r in rows]
    mistakes: Counter = Counter()
    for c in valid:
        mistakes.update(c["mistakes"])
    edge_types: Counter = Counter()
    entity_types: Counter = Counter()
    for r in rows:
        if r["output"]:
            edge_types.update(e["type"] for e in r["output"]["edges"])
            entity_types.update(e["type"] for e in r["output"]["entities"])
    by_group: dict = {}
    for r, c in zip(rows, checks, strict=True):
        g = by_group.setdefault(f"{r['site']}/{r['lang']}", [])
        g.append((r, c))

    n = len(rows)
    sum_in, sum_out = sum(tin), sum(tout)
    report = {
        "chunks": n,
        "json_valid": sum(c["json_valid"] for c in checks),
        "strict_check_edges_ok": sum(r["check"].get("edges_ok", 0) for r in rows),
        "entities_per_chunk": round(statistics.mean(c["entities"] for c in valid), 2),
        "entities_ok_per_chunk": round(statistics.mean(c["entities_ok"] for c in valid), 2),
        "edges_per_chunk": round(statistics.mean(c["edges"] for c in valid), 2),
        "edges_ok_per_chunk": round(statistics.mean(c["edges_ok"] for c in valid), 2),
        "edges_total": sum(c["edges"] for c in valid),
        "edges_ok_total": sum(c["edges_ok"] for c in valid),
        "entities_total": sum(c["entities"] for c in valid),
        "entities_ok_total": sum(c["entities_ok"] for c in valid),
        "chunks_with_no_edges": sum(1 for c in valid if c["edges"] == 0),
        "seconds_mean": round(statistics.mean(secs), 1),
        "seconds_median": round(statistics.median(secs), 1),
        "seconds_max": max(secs),
        "seconds_total": round(sum(secs)),
        "output_tokens_per_second": round(sum_out / sum(secs), 1),
        "input_tokens_mean": round(statistics.mean(tin)),
        "output_tokens_mean": round(statistics.mean(tout)),
        "output_tokens_max": max(tout),
        "input_tokens_total": sum_in,
        "output_tokens_total": sum_out,
        "dataset_chunks": total_chunks,
        "dataset_hours_qwen3_8b": round(statistics.mean(secs) * total_chunks / 3600, 1),
        "entity_types": entity_types,
        "edge_types": edge_types,
        "mistakes": mistakes.most_common(),
        "by_group": {
            g: {
                "chunks": len(v),
                "seconds_mean": round(statistics.mean(r["seconds"] for r, _ in v), 1),
                "edges_ok": sum(c.get("edges_ok", 0) for _, c in v),
                "edges": sum(c.get("edges", 0) for _, c in v),
            }
            for g, v in sorted(by_group.items())
        },
    }
    # Hosted cost, from the tokens qwen3 counted, scaled to every chunk.
    # Claude counts tokens with its own tokenizer, so the result is also
    # given with 30% more tokens. Ollama pretty-prints the JSON; compact
    # JSON (what a P16 job would ask for) needs fewer output tokens.
    scale = total_chunks / n
    ds_in, ds_out = sum_in * scale, sum_out * scale
    compact = [
        len(json.dumps(r["output"], ensure_ascii=False, separators=(",", ":"))) / len(r["raw"])
        for r in rows
        if r["output"]
    ]
    ratio = statistics.mean(compact)

    def cost(tokens_in: float, tokens_out: float, batch: bool = False) -> float:
        rate_in, rate_out = (HAIKU_BATCH_IN, HAIKU_BATCH_OUT) if batch else (HAIKU_IN, HAIKU_OUT)
        return round(tokens_in / 1e6 * rate_in + tokens_out / 1e6 * rate_out, 2)

    report["compact_json_chars_ratio"] = round(ratio, 3)
    report["haiku_dataset_tokens"] = {"input": round(ds_in), "output": round(ds_out)}
    report["haiku_cost_usd"] = {
        "the_50_chunks": round(sum_in / 1e6 * HAIKU_IN + sum_out / 1e6 * HAIKU_OUT, 4),
        "per_100_chunks": round((sum_in / n * HAIKU_IN + sum_out / n * HAIKU_OUT) * 100 / 1e6, 4),
        "dataset_standard": cost(ds_in, ds_out),
        "dataset_standard_plus_30pct": cost(ds_in * 1.3, ds_out * 1.3),
        "dataset_batch": cost(ds_in, ds_out, batch=True),
        "dataset_batch_plus_30pct": cost(ds_in * 1.3, ds_out * 1.3, batch=True),
        "dataset_standard_compact_json": cost(ds_in, ds_out * ratio),
    }
    print(json.dumps(report, ensure_ascii=False, indent=1, default=dict))


if __name__ == "__main__":
    main()
