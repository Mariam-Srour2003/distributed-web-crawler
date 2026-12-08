"""A fake provider for tests and CI: deterministic, offline, no key, free.

The vectors and scores come from hashes and shared words, so tests can
check what a pipeline does with them without any real model.
"""

import hashlib
import json
import math
import re
import time
from collections.abc import Callable
from typing import Any

from crawler.models.interface import Completion, Embeddings, Ranking, Usage

WORD = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    return [word.lower() for word in WORD.findall(text)]


class FakeEmbeddingModel:
    def __init__(self, dimensions: int = 16, seconds_per_call: float = 0.0) -> None:
        self.name = f"fake:embed-{dimensions}"
        self.dimensions = dimensions
        # A pause per call, so a test can kill a worker in the middle of a job.
        self.seconds_per_call = seconds_per_call

    def _vector(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [(digest[i % len(digest)] - 127.5) / 127.5 for i in range(self.dimensions)]
        norm = math.sqrt(sum(value * value for value in raw)) or 1.0
        return [value / norm for value in raw]

    def embed(self, texts: list[str]) -> Embeddings:
        if self.seconds_per_call:
            time.sleep(self.seconds_per_call)
        tokens = sum(len(_tokens(text)) for text in texts)
        return Embeddings(
            vectors=[self._vector(text) for text in texts],
            usage=Usage(input_tokens=tokens),
        )


class FakeLanguageModel:
    """Answers with a fixed text, or with what `responder` returns.

    With a schema, the answer must be JSON; it is parsed into `data`.
    """

    def __init__(self, responder: Callable[[str, str], str] | None = None) -> None:
        self.name = "fake:llm"
        self._responder = responder or (lambda _system, _prompt: "{}")

    def complete(
        self,
        system: str,
        prompt: str,
        *,
        schema: dict[str, Any] | None = None,
        max_tokens: int = 1024,
    ) -> Completion:
        text = self._responder(system, prompt)
        data = json.loads(text) if schema is not None else None
        usage = Usage(
            input_tokens=len(_tokens(system)) + len(_tokens(prompt)),
            output_tokens=min(len(_tokens(text)), max_tokens),
        )
        return Completion(text=text, data=data, usage=usage)


class FakeReranker:
    """Scores a passage by the share of the query's words it contains."""

    def __init__(self) -> None:
        self.name = "fake:rerank"

    def rerank(self, query: str, passages: list[str]) -> Ranking:
        wanted = set(_tokens(query))
        scores = [
            len(wanted & set(_tokens(passage))) / len(wanted) if wanted else 0.0
            for passage in passages
        ]
        tokens = len(wanted) * len(passages) + sum(len(_tokens(p)) for p in passages)
        return Ranking(scores=scores, usage=Usage(input_tokens=tokens))
