"""The Ollama providers, against a fake Ollama server: no model, no network."""

import json

import httpx
import pytest

from crawler.core.settings import Settings
from crawler.models import registry
from crawler.models.interface import EmbeddingModel, LanguageModel
from crawler.models.providers.ollama import OllamaEmbeddingModel, OllamaError, OllamaLanguageModel


def fake_ollama(handler) -> httpx.Client:
    """An httpx client whose requests go to `handler` instead of Ollama."""
    seen: list[dict] = []

    def respond(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append({"path": request.url.path, "body": body})
        return handler(request.url.path, body)

    client = httpx.Client(base_url="http://ollama.test", transport=httpx.MockTransport(respond))
    client.seen = seen  # type: ignore[attr-defined]
    return client


def test_the_registry_builds_the_ollama_providers_from_settings():
    settings = Settings(ollama_base_url="http://host.docker.internal:11434")
    llm = registry.language_model(settings)
    embedder = registry.embedding_model(settings)
    assert isinstance(llm, LanguageModel)
    assert isinstance(embedder, EmbeddingModel)
    assert llm.name == "ollama:qwen3:8b"
    assert (embedder.name, embedder.dimensions) == ("ollama:bge-m3", 1024)


def test_embed_sends_every_text_in_one_call_and_keeps_the_usage():
    client = fake_ollama(
        lambda _path, body: httpx.Response(
            200,
            json={
                "embeddings": [[0.5, 0.5, 0.5]] * len(body["input"]),
                "prompt_eval_count": 12,
                "total_duration": 250_000_000,
            },
        )
    )
    model = OllamaEmbeddingModel("unused", dimensions=3, client=client)
    result = model.embed(["شقة في الأشرفية", "flat in Achrafieh"])
    assert client.seen == [
        {
            "path": "/api/embed",
            "body": {"model": "bge-m3", "input": ["شقة في الأشرفية", "flat in Achrafieh"]},
        }
    ]
    assert len(result.vectors) == 2
    assert result.usage.input_tokens == 12
    assert result.usage.seconds == pytest.approx(0.25)
    assert result.usage.cost_usd == 0


def test_the_embedding_model_can_be_kept_on_the_cpu():
    # D-097: on a 6 GB GPU, bge-m3 on the CPU stays loaded beside qwen3:8b.
    client = fake_ollama(
        lambda _path, body: httpx.Response(200, json={"embeddings": [[1.0, 0.0, 0.0]]})
    )
    OllamaEmbeddingModel("unused", dimensions=3, num_gpu=0, client=client).embed(["flat"])
    assert client.seen[0]["body"]["options"] == {"num_gpu": 0}


def test_embed_with_no_text_makes_no_call():
    client = fake_ollama(lambda _path, _body: httpx.Response(500))
    assert OllamaEmbeddingModel("unused", client=client).embed([]).vectors == []
    assert client.seen == []


@pytest.mark.parametrize(
    "payload",
    [{"embeddings": [[0.1, 0.2, 0.3]]}, {"embeddings": [[0.1, 0.2]] * 2}],
    ids=["one vector missing", "wrong dimensions"],
)
def test_embed_rejects_an_answer_that_does_not_fit(payload):
    client = fake_ollama(lambda _path, _body: httpx.Response(200, json=payload))
    model = OllamaEmbeddingModel("unused", dimensions=3, client=client)
    with pytest.raises(OllamaError):
        model.embed(["a", "b"])


def test_an_error_from_ollama_is_raised_with_its_message():
    client = fake_ollama(
        lambda _path, _body: httpx.Response(404, json={"error": 'model "bge-m3" not found'})
    )
    with pytest.raises(OllamaError, match="not found"):
        OllamaEmbeddingModel("unused", client=client).embed(["a"])


def test_chat_with_a_schema_asks_for_it_and_parses_the_json():
    client = fake_ollama(
        lambda _path, _body: httpx.Response(
            200,
            json={
                "message": {"role": "assistant", "content": '{"entities": []}'},
                "prompt_eval_count": 300,
                "eval_count": 8,
                "total_duration": 2_000_000_000,
            },
        )
    )
    model = OllamaLanguageModel("unused", client=client)
    schema = {"type": "object", "properties": {"entities": {"type": "array"}}}
    answer = model.complete("Extract.", "A flat near LAU.", schema=schema, max_tokens=500)
    body = client.seen[0]["body"]
    assert client.seen[0]["path"] == "/api/chat"
    assert body["format"] == schema
    assert body["think"] is False
    assert body["stream"] is False
    assert body["options"]["num_predict"] == 500
    assert body["options"]["temperature"] == 0.0
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert answer.data == {"entities": []}
    assert (answer.usage.input_tokens, answer.usage.output_tokens) == (300, 8)
    assert answer.usage.seconds == pytest.approx(2.0)


@pytest.mark.parametrize("content", ['{"entities": [', "[1, 2]", "not json"])
def test_chat_output_that_is_not_a_json_object_gives_no_data(content):
    client = fake_ollama(
        lambda _path, _body: httpx.Response(200, json={"message": {"content": content}})
    )
    answer = OllamaLanguageModel("unused", client=client).complete("s", "p", schema={})
    assert answer.data is None
    assert answer.text == content


def test_chat_without_a_schema_sends_no_format():
    client = fake_ollama(
        lambda _path, _body: httpx.Response(200, json={"message": {"content": "Hello"}})
    )
    answer = OllamaLanguageModel("unused", client=client).complete("s", "p")
    assert "format" not in client.seen[0]["body"]
    assert (answer.text, answer.data) == ("Hello", None)
