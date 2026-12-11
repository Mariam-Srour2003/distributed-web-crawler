"""The `bge-reranker` provider: a client of the small re-ranker service (P17).

Ollama cannot serve a cross-encoder, so the re-ranker runs in its own
container (`services/reranker`, compose profile `rerank`), which loads
`BAAI/bge-reranker-v2-m3` and answers `POST /rerank` with one score per
passage. This client only speaks HTTP; it holds no model.
"""

import time

import httpx

from crawler.models.interface import Ranking, Usage

# Scoring 20 passages of up to 1,800 characters on a CPU: seconds, not
# minutes. The answer job's own time limit (240 s) is the outer bound.
RERANK_TIMEOUT = 120.0


class RerankServiceError(RuntimeError):
    """The re-ranker service answered with an error or with the wrong shape."""


class RerankServiceModel:
    def __init__(self, base_url: str, model: str, *, client: httpx.Client | None = None) -> None:
        self.name = f"bge-reranker:{model}"
        self.model = model
        self._client = client or httpx.Client(base_url=base_url, timeout=RERANK_TIMEOUT)

    def rerank(self, query: str, passages: list[str]) -> Ranking:
        if not passages:
            return Ranking(scores=[])
        started = time.perf_counter()
        response = self._client.post("/rerank", json={"query": query, "passages": passages})
        if response.status_code != 200:
            raise RerankServiceError(f"re-ranker answered {response.status_code}")
        payload = response.json()
        scores = payload.get("scores")
        if not isinstance(scores, list) or len(scores) != len(passages):
            raise RerankServiceError(f"asked for {len(passages)} scores, got {len(scores or [])}")
        return Ranking(
            scores=[float(score) for score in scores],
            usage=Usage(
                input_tokens=int(payload.get("tokens", 0)),
                seconds=time.perf_counter() - started,
            ),
        )
