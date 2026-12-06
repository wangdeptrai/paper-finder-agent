from pathlib import Path

import httpx

from paperfinder.config import Settings
from paperfinder.llm_client import OllamaClient


def _settings() -> Settings:
    return Settings(
        semantic_scholar_enabled=False,
        semantic_scholar_api_key=None,
        openalex_api_key=None,
        openalex_mailto=None,
        artifact_dir=Path("artifacts"),
        ollama_base_url="http://ollama.test",
        ollama_model="qwen3.5:4b",
        ollama_model_digest="digest-123",
    )


async def test_ollama_success_is_typed_and_cached() -> None:
    calls = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        assert request.url.path == "/api/generate"
        body = request.read()
        assert b'"stream":false' in body
        return httpx.Response(
            200,
            json={
                "model": "qwen3.5:4b",
                "response": '{"topical_grade": 3}',
                "prompt_eval_count": 12,
                "eval_count": 8,
            },
        )

    client = OllamaClient(_settings())
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        first = await client.generate_json("hello", client=http_client)
        second = await client.generate_json("hello", client=http_client)
    assert first.ok and first.output == {"topical_grade": 3}
    assert first.model_digest == "digest-123"
    assert second.cache_hit
    assert calls == 1


async def test_ollama_malformed_json_is_visible_and_not_cached() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"model": "qwen3.5:4b", "response": "not-json"})

    client = OllamaClient(_settings())
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        result = await client.generate_json("hello", client=http_client)
    assert not result.ok
    assert result.error_code == "malformed_json"
    assert result.raw_response_sha256 is not None


async def test_ollama_unavailable_is_degraded_without_model_fallback() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "model not found"})

    client = OllamaClient(_settings())
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        result = await client.generate_json("hello", client=http_client)
    assert not result.ok
    assert result.error_code == "http_error"
    assert result.model == "qwen3.5:4b"
