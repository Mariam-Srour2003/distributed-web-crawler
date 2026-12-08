"""One interface for every model call: embeddings, the LLM, the re-ranker.

Phase 2 code asks the registry for a model of a role and calls it through
these protocols only, so a model is swapped by configuration (decision
D-077). Every result carries its `Usage`, which the meter adds up for the
cost report. Model calls run only in queued pipeline jobs, never inside
an API request and never in crawling or cleaning (`CLAUDE.md`).
"""

from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class Usage:
    """What one call cost: tokens, time and money (0 for local models)."""

    input_tokens: int = 0
    output_tokens: int = 0
    seconds: float = 0.0
    cost_usd: float = 0.0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            seconds=self.seconds + other.seconds,
            cost_usd=self.cost_usd + other.cost_usd,
        )


@dataclass(frozen=True)
class Embeddings:
    vectors: list[list[float]]
    usage: Usage = field(default_factory=Usage)


@dataclass(frozen=True)
class Completion:
    text: str
    # The parsed JSON when a schema was asked for; None otherwise.
    data: dict[str, Any] | None = None
    usage: Usage = field(default_factory=Usage)


@dataclass(frozen=True)
class Ranking:
    # One score per passage, in the order the passages were given.
    scores: list[float]
    usage: Usage = field(default_factory=Usage)


@runtime_checkable
class EmbeddingModel(Protocol):
    # "provider:model", also part of every cache key.
    name: str
    dimensions: int

    def embed(self, texts: list[str]) -> Embeddings: ...


@runtime_checkable
class LanguageModel(Protocol):
    name: str

    def complete(
        self,
        system: str,
        prompt: str,
        *,
        schema: dict[str, Any] | None = None,
        max_tokens: int = 1024,
    ) -> Completion: ...


@runtime_checkable
class Reranker(Protocol):
    name: str

    def rerank(self, query: str, passages: list[str]) -> Ranking: ...
