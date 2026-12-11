"""The model interface skeleton (P11): fake provider, registry, cache keys, meter.

No real model is called: the fake provider is offline and free.
"""

import pytest

from crawler.core.settings import Settings
from crawler.models import registry
from crawler.models.cache import cache_key, text_hash
from crawler.models.interface import EmbeddingModel, LanguageModel, Reranker, Usage
from crawler.models.meter import Meter
from crawler.models.providers.fake import FakeEmbeddingModel, FakeLanguageModel, FakeReranker


def fake_settings(**values) -> Settings:
    return Settings(
        llm_provider="fake", embedding_provider="fake", reranker_provider="fake", **values
    )


def test_the_defaults_are_local_models_and_need_no_key():
    settings = Settings()
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "qwen3:8b"
    assert settings.embedding_provider == "ollama"
    assert settings.embedding_model == "bge-m3"
    assert settings.reranker_provider == "none"
    assert settings.anthropic_api_key == ""


def test_the_fake_providers_follow_the_interface():
    settings = fake_settings()
    assert isinstance(registry.language_model(settings), LanguageModel)
    assert isinstance(registry.embedding_model(settings), EmbeddingModel)
    assert isinstance(registry.reranker(settings), Reranker)


def test_re_ranking_is_off_by_default():
    assert registry.reranker(Settings(reranker_provider="none")) is None


def test_an_unknown_provider_fails_clearly():
    # The re-ranker planned for P17 is built now (D-124): nothing is planned.
    assert registry.PLANNED == {}
    settings = Settings().model_copy(update={"reranker_provider": "cohere"})
    with pytest.raises(registry.ProviderNotAvailable, match=r"unknown re-ranker provider 'cohere'"):
        registry.reranker(settings)


def test_the_anthropic_provider_is_not_built_and_says_why():
    with pytest.raises(registry.ProviderNotAvailable, match=r"not built: local models.*D-090"):
        registry.language_model(Settings(llm_provider="anthropic"))


def test_fake_embeddings_are_deterministic_unit_vectors():
    model = FakeEmbeddingModel(dimensions=8)
    first = model.embed(["شقة للإيجار في بيروت", "apartment for rent"])
    again = model.embed(["شقة للإيجار في بيروت"])
    assert first.vectors[0] == again.vectors[0]
    assert first.vectors[0] != first.vectors[1]
    for vector in first.vectors:
        assert len(vector) == 8
        assert sum(value * value for value in vector) == pytest.approx(1.0)
    assert first.usage.input_tokens > 0


def test_the_fake_llm_parses_json_when_a_schema_is_asked():
    model = FakeLanguageModel(lambda _system, prompt: '{"places": ["Badaro"]}')
    answer = model.complete("Extract.", "A flat in Badaro.", schema={"type": "object"})
    assert answer.data == {"places": ["Badaro"]}
    plain = model.complete("Say.", "Hello.")
    assert plain.data is None


def test_the_fake_reranker_prefers_passages_with_the_query_words():
    ranking = FakeReranker().rerank(
        "apartment near LAU Byblos", ["office in Hamra", "apartment in Blat near LAU Byblos"]
    )
    assert ranking.scores[1] > ranking.scores[0]


def test_a_cache_key_changes_with_each_of_its_parts():
    base = cache_key("embed", "ollama:bge-m3", text_hash("text"), "v1")
    assert base == cache_key("embed", "ollama:bge-m3", text_hash("text"), "v1")
    assert base != cache_key("extract", "ollama:bge-m3", text_hash("text"), "v1")
    assert base != cache_key("embed", "fake:embed-16", text_hash("text"), "v1")
    assert base != cache_key("embed", "ollama:bge-m3", text_hash("other"), "v1")
    assert base != cache_key("embed", "ollama:bge-m3", text_hash("text"), "v2")


def test_the_meter_adds_up_tokens_time_and_cost_per_model():
    meter = Meter()
    meter.record("a", Usage(input_tokens=10, output_tokens=2, seconds=0.5, cost_usd=0.01))
    meter.record("a", Usage(input_tokens=5, output_tokens=1, seconds=0.25, cost_usd=0.02))
    meter.record("b", Usage(input_tokens=1))
    calls, usage = meter.totals()["a"]
    assert calls == 2
    assert (usage.input_tokens, usage.output_tokens) == (15, 3)
    assert usage.seconds == pytest.approx(0.75)
    assert usage.cost_usd == pytest.approx(0.03)
    assert meter.total().input_tokens == 16
