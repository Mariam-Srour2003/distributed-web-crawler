"""Which model serves each role, chosen by configuration (decision D-077).

The fake provider serves tests and CI. Ollama (P12) serves `qwen3:8b`
and `bge-m3`. The others are named here so that a wrong setting fails
with a clear message: Anthropic for Claude Haiku 5.5 (after Mariam's
decision on a paid key) and the `bge-reranker-v2-m3` service (P17).
"""

from crawler.core.settings import Settings
from crawler.models.interface import EmbeddingModel, LanguageModel, Reranker
from crawler.models.providers.fake import FakeEmbeddingModel, FakeLanguageModel, FakeReranker
from crawler.models.providers.ollama import OllamaEmbeddingModel, OllamaLanguageModel

PLANNED = {
    "anthropic": "P13 or later, after the decision on a paid key",
    "bge-reranker": "P17",
}


class ProviderNotAvailable(RuntimeError):
    """The configured provider is not built yet, or not known."""


def _missing(role: str, provider: str) -> ProviderNotAvailable:
    if provider in PLANNED:
        return ProviderNotAvailable(
            f"the {role} provider {provider!r} is planned for {PLANNED[provider]} and not built yet"
        )
    return ProviderNotAvailable(f"unknown {role} provider {provider!r}")


def language_model(settings: Settings) -> LanguageModel:
    if settings.llm_provider == "fake":
        return FakeLanguageModel()
    if settings.llm_provider == "ollama":
        return OllamaLanguageModel(settings.ollama_base_url, settings.llm_model)
    raise _missing("LLM", settings.llm_provider)


def embedding_model(settings: Settings) -> EmbeddingModel:
    if settings.embedding_provider == "fake":
        return FakeEmbeddingModel()
    if settings.embedding_provider == "ollama":
        return OllamaEmbeddingModel(
            settings.ollama_base_url, settings.embedding_model, settings.embedding_dimensions
        )
    raise _missing("embedding", settings.embedding_provider)


def reranker(settings: Settings) -> Reranker | None:
    """None when re-ranking is switched off (the default)."""
    if settings.reranker_provider == "none":
        return None
    if settings.reranker_provider == "fake":
        return FakeReranker()
    raise _missing("re-ranker", settings.reranker_provider)
