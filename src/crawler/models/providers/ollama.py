"""Local models through Ollama's HTTP API: `bge-m3` embeddings and `qwen3:8b` chat.

The address is a setting (`OLLAMA_BASE_URL`): the compose service, or
the Ollama installed on the host (`http://host.docker.internal:11434`).
Local models cost nothing, so `Usage.cost_usd` stays 0; the tokens and
seconds Ollama reports are kept for the meter.

Only queued pipeline jobs call these classes, never an API request or
the crawler (`CLAUDE.md`).
"""

import json
import time
from typing import Any

import httpx

from crawler.models.interface import Completion, Embeddings, Usage

# Embedding a batch is quick; one extraction on a laptop GPU can take a
# minute, and the first call also loads the model into memory.
EMBED_TIMEOUT = 120.0
CHAT_TIMEOUT = 600.0


class OllamaError(RuntimeError):
    """Ollama answered with an error, or with something we cannot read."""


def _post(client: httpx.Client, path: str, body: dict[str, Any]) -> dict[str, Any]:
    response = client.post(path, json=body)
    if response.status_code != 200:
        raise OllamaError(f"{path} returned {response.status_code}: {response.text[:300]}")
    return response.json()


def _seconds(payload: dict[str, Any], started: float) -> float:
    # Ollama reports nanoseconds; fall back to the wall clock.
    if payload.get("total_duration"):
        return payload["total_duration"] / 1e9
    return time.perf_counter() - started


class OllamaEmbeddingModel:
    def __init__(
        self,
        base_url: str,
        model: str = "bge-m3",
        dimensions: int = 1024,
        *,
        num_gpu: int = -1,
        client: httpx.Client | None = None,
    ) -> None:
        self.name = f"ollama:{model}"
        self.model = model
        self.dimensions = dimensions
        # -1: Ollama decides; 0: the CPU only (decision D-097).
        self.num_gpu = num_gpu
        self._client = client or httpx.Client(base_url=base_url, timeout=EMBED_TIMEOUT)

    def embed(self, texts: list[str]) -> Embeddings:
        if not texts:
            return Embeddings(vectors=[])
        started = time.perf_counter()
        body: dict[str, Any] = {"model": self.model, "input": texts}
        if self.num_gpu >= 0:
            body["options"] = {"num_gpu": self.num_gpu}
        payload = _post(self._client, "/api/embed", body)
        vectors = payload.get("embeddings") or []
        if len(vectors) != len(texts):
            raise OllamaError(f"asked for {len(texts)} vectors, got {len(vectors)}")
        for vector in vectors:
            if len(vector) != self.dimensions:
                raise OllamaError(f"expected {self.dimensions} dimensions, got {len(vector)}")
        usage = Usage(
            input_tokens=payload.get("prompt_eval_count", 0),
            seconds=_seconds(payload, started),
        )
        return Embeddings(vectors=vectors, usage=usage)


class OllamaLanguageModel:
    """Chat completion. With a schema, Ollama constrains the output to it.

    `data` is the parsed JSON when a schema was asked for and the text is
    valid JSON, None otherwise: the caller counts and rejects bad output.
    Thinking is switched off: `qwen3` would otherwise write its reasoning
    first, which costs time and tokens and is not used.
    """

    def __init__(
        self,
        base_url: str,
        model: str = "qwen3:8b",
        *,
        temperature: float = 0.0,
        context_tokens: int = 8192,
        client: httpx.Client | None = None,
    ) -> None:
        self.name = f"ollama:{model}"
        self.model = model
        self.temperature = temperature
        self.context_tokens = context_tokens
        self._client = client or httpx.Client(base_url=base_url, timeout=CHAT_TIMEOUT)

    def complete(
        self,
        system: str,
        prompt: str,
        *,
        schema: dict[str, Any] | None = None,
        max_tokens: int = 1024,
    ) -> Completion:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": max_tokens,
                "num_ctx": self.context_tokens,
            },
        }
        if schema is not None:
            body["format"] = schema
        started = time.perf_counter()
        payload = _post(self._client, "/api/chat", body)
        text = (payload.get("message") or {}).get("content", "")
        data = None
        if schema is not None:
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            data = parsed if isinstance(parsed, dict) else None
        usage = Usage(
            input_tokens=payload.get("prompt_eval_count", 0),
            output_tokens=payload.get("eval_count", 0),
            seconds=_seconds(payload, started),
        )
        return Completion(text=text, data=data, usage=usage)
