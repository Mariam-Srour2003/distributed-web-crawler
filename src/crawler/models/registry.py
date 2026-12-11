"""Which model serves each role, chosen by configuration (decision D-077).

The fake provider serves tests and CI. Ollama (P12) serves `qwen3:8b`
and `bge-m3`. The others are named here so that a wrong setting fails
with a clear message: Anthropic (not built: local models were chosen,
decision D-090; the interface allows adding it) and the
`bge-reranker-v2-m3` service (P17).
"""

from crawler.core.settings import Settings
from crawler.models.interface import EmbeddingModel, LanguageModel, Reranker
from crawler.models.providers.fake import (
    FakeEmbeddingModel,
    FakeLanguageModel,
    FakeReranker,
    scripted_answer,
)
from crawler.models.providers.ollama import OllamaEmbeddingModel, OllamaLanguageModel
from crawler.models.providers.rerank_service import RerankServiceModel

PLANNED: dict[str, str] = {}
# Named, but not built, by decision.
NOT_BUILT = {
    "anthropic": "local models were chosen (decision D-090); the model interface allows adding it",
}


class ProviderNotAvailable(RuntimeError):
    """The configured provider is not built yet, or not known."""


def _missing(role: str, provider: str) -> ProviderNotAvailable:
    if provider in NOT_BUILT:
        return ProviderNotAvailable(
            f"the {role} provider {provider!r} is not built: {NOT_BUILT[provider]}"
        )
    if provider in PLANNED:
        return ProviderNotAvailable(
            f"the {role} provider {provider!r} is planned for {PLANNED[provider]} and not built yet"
        )
    return ProviderNotAvailable(f"unknown {role} provider {provider!r}")


def language_model(settings: Settings) -> LanguageModel:
    if settings.llm_provider == "fake":
        return FakeLanguageModel(scripted_answer)
    if settings.llm_provider == "ollama":
        return OllamaLanguageModel(
            settings.ollama_base_url,
            settings.llm_model,
            context_tokens=settings.llm_context_tokens,
        )
    raise _missing("LLM", settings.llm_provider)


def embedding_model_name(settings: Settings) -> str:
    """The name `embedding_model` would give, without building the model.

    The API reads cached vectors by this name and never calls a model.
    """
    if settings.embedding_provider == "fake":
        return f"fake:embed-{settings.embedding_dimensions}"
    return f"{settings.embedding_provider}:{settings.embedding_model}"


def embedding_model(settings: Settings) -> EmbeddingModel:
    if settings.embedding_provider == "fake":
        return FakeEmbeddingModel(settings.embedding_dimensions, settings.fake_embed_seconds)
    if settings.embedding_provider == "ollama":
        return OllamaEmbeddingModel(
            settings.ollama_base_url,
            settings.embedding_model,
            settings.embedding_dimensions,
            num_gpu=settings.ollama_embed_num_gpu,
        )
    raise _missing("embedding", settings.embedding_provider)


def reranker(settings: Settings) -> Reranker | None:
    """None when re-ranking is switched off (the default)."""
    if settings.reranker_provider == "none":
        return None
    if settings.reranker_provider == "fake":
        return FakeReranker()
    if settings.reranker_provider == "bge-reranker":
        return RerankServiceModel(settings.reranker_url, settings.reranker_model)
    raise _missing("re-ranker", settings.reranker_provider)
