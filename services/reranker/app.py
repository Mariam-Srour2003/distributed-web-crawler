"""The re-ranker service (P17, decision D-124).

A cross-encoder behind one HTTP call, because Ollama cannot serve one:

    POST /rerank  {"query": "...", "passages": ["...", ...]}
    ->            {"scores": [0.93, 0.02, ...], "tokens": 1234}
    GET  /health  {"ok": true, "model": "..."}

The model (`RERANKER_MODEL`, by default `BAAI/bge-reranker-v2-m3`) is
read from the Hugging Face cache in the `reranker-models` volume. It is
downloaded once, by `docker compose --profile rerank up reranker`, and
only after Mariam's yes (CLAUDE.md: no download without asking). The
service runs on the CPU, one request at a time.

It holds no listing and stores nothing: it scores the passages it is
sent and forgets them.
"""

import os
import threading

import torch
from fastapi import FastAPI
from pydantic import BaseModel, Field
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL = os.environ.get("RERANKER_MODEL", "BAAI/bge-reranker-v2-m3")
# A fixed revision of the model's repository (D-124): the same weights on
# every machine, whatever is pushed to the repository later.
REVISION = os.environ.get("RERANKER_REVISION", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e")
# The model reads at most this many tokens of a question and a passage.
MAX_LENGTH = int(os.environ.get("RERANKER_MAX_LENGTH", "512"))
BATCH = int(os.environ.get("RERANKER_BATCH", "8"))
torch.set_num_threads(int(os.environ.get("RERANKER_THREADS", "4")))

tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
model = AutoModelForSequenceClassification.from_pretrained(MODEL, revision=REVISION)
model.eval()
lock = threading.Lock()

app = FastAPI(title="reranker")


class Request(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    passages: list[str] = Field(max_length=100)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "model": MODEL, "revision": REVISION}


@app.post("/rerank")
def rerank(request: Request) -> dict:
    scores: list[float] = []
    tokens = 0
    with lock, torch.inference_mode():
        for start in range(0, len(request.passages), BATCH):
            batch = request.passages[start : start + BATCH]
            encoded = tokenizer(
                [request.query] * len(batch),
                batch,
                padding=True,
                truncation="only_second",
                max_length=MAX_LENGTH,
                return_tensors="pt",
            )
            tokens += int(encoded["attention_mask"].sum())
            logits = model(**encoded).logits.view(-1).float()
            scores.extend(torch.sigmoid(logits).tolist())
    return {"scores": scores, "tokens": tokens}
