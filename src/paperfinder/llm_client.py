"""Bounded, cached Ollama JSON generation with auditable outcomes."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
from pydantic import BaseModel, Field

from .config import Settings


class OllamaGenerationResult(BaseModel):
    """Typed success or visible degraded result for one generation attempt."""

    ok: bool
    model: str
    model_digest: str | None = None
    prompt_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_response_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    duration_ms: float = Field(ge=0)
    prompt_eval_count: int | None = Field(default=None, ge=0)
    eval_count: int | None = Field(default=None, ge=0)
    output: dict[str, Any] | None = None
    raw_text: str | None = None
    error_code: str | None = None
    error_detail: str | None = None
    cache_hit: bool = False


@dataclass
class OllamaClient:
    """One-model client; it never falls back to a different model."""

    settings: Settings
    _cache: dict[str, OllamaGenerationResult] = field(default_factory=dict)

    @property
    def certificate_digest(self) -> str:
        """Identity written into certificates: always the model actually called."""

        return self.settings.ollama_model_digest or f"ollama:{self.settings.ollama_model}"

    def _cache_key(self, prompt: str) -> str:
        payload = {
            "think": self.settings.llm_think,
            "model": self.settings.ollama_model,
            "model_digest": self.settings.ollama_model_digest,
            "prompt": prompt,
            "num_ctx": self.settings.ollama_num_ctx,
            "num_predict": self.settings.ollama_num_predict,
            "temperature": self.settings.ollama_temperature,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    @staticmethod
    def _prompt_hash(prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    async def generate_json(
        self,
        prompt: str,
        *,
        client: httpx.AsyncClient | None = None,
        retries: int = 1,
    ) -> OllamaGenerationResult:
        """Generate one JSON object, retrying only request/5xx failures."""

        key = self._cache_key(prompt)
        cached = self._cache.get(key)
        if cached is not None:
            return cached.model_copy(update={"cache_hit": True})

        owns_client = client is None
        http_client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(self.settings.llm_timeout_s), follow_redirects=True
        )
        prompt_hash = self._prompt_hash(prompt)
        payload = {
            "model": self.settings.ollama_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "think": self.settings.llm_think,
            "options": {
                "temperature": self.settings.ollama_temperature,
                "num_ctx": self.settings.ollama_num_ctx,
                "num_predict": self.settings.ollama_num_predict,
            },
        }
        started = time.perf_counter()
        attempts = max(0, retries) + 1
        try:
            for attempt in range(attempts):
                try:
                    response = await http_client.post(
                        f"{self.settings.ollama_base_url}/api/generate",
                        json=payload,
                        # Generation (and a cold model load) is far slower than
                        # the scholarly-API timeout carried by a shared client.
                        timeout=httpx.Timeout(self.settings.llm_timeout_s),
                    )
                    if response.status_code >= 500 and attempt + 1 < attempts:
                        continue
                    response.raise_for_status()
                    envelope = response.json()
                    if not isinstance(envelope, dict):
                        return self._degraded(
                            prompt_hash,
                            started,
                            "invalid_envelope",
                            "Ollama response envelope must be a JSON object",
                        )
                    raw_text = envelope.get("response")
                    if not isinstance(raw_text, str):
                        return self._degraded(
                            prompt_hash,
                            started,
                            "missing_response_text",
                            "Ollama response did not contain a string response field",
                        )
                    raw_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
                    try:
                        output = json.loads(raw_text)
                    except json.JSONDecodeError as exc:
                        return self._degraded(
                            prompt_hash,
                            started,
                            "malformed_json",
                            str(exc),
                            raw_text=raw_text,
                            raw_response_sha256=raw_hash,
                            envelope=envelope,
                        )
                    if not isinstance(output, dict):
                        return self._degraded(
                            prompt_hash,
                            started,
                            "json_not_object",
                            "structured output must be a JSON object",
                            raw_text=raw_text,
                            raw_response_sha256=raw_hash,
                            envelope=envelope,
                        )
                    result = OllamaGenerationResult(
                        ok=True,
                        model=str(envelope.get("model") or self.settings.ollama_model),
                        model_digest=self.certificate_digest,
                        prompt_sha256=prompt_hash,
                        raw_response_sha256=raw_hash,
                        duration_ms=(time.perf_counter() - started) * 1000,
                        prompt_eval_count=envelope.get("prompt_eval_count"),
                        eval_count=envelope.get("eval_count"),
                        output=output,
                        raw_text=raw_text,
                    )
                    self._cache[key] = result
                    return result
                except (httpx.RequestError, httpx.TimeoutException) as exc:
                    if attempt + 1 < attempts:
                        continue
                    return self._degraded(prompt_hash, started, "transport_error", str(exc))
                except httpx.HTTPStatusError as exc:
                    return self._degraded(
                        prompt_hash, started, "http_error", f"HTTP {exc.response.status_code}"
                    )
                except ValueError as exc:
                    return self._degraded(prompt_hash, started, "invalid_envelope", str(exc))
            return self._degraded(prompt_hash, started, "retry_exhausted", "request retries exhausted")
        finally:
            if owns_client:
                await http_client.aclose()

    def _degraded(
        self,
        prompt_hash: str,
        started: float,
        error_code: str,
        detail: str,
        *,
        raw_text: str | None = None,
        raw_response_sha256: str | None = None,
        envelope: dict[str, Any] | None = None,
    ) -> OllamaGenerationResult:
        return OllamaGenerationResult(
            ok=False,
            model=str((envelope or {}).get("model") or self.settings.ollama_model),
            model_digest=self.certificate_digest,
            prompt_sha256=prompt_hash,
            raw_response_sha256=raw_response_sha256,
            duration_ms=(time.perf_counter() - started) * 1000,
            prompt_eval_count=(envelope or {}).get("prompt_eval_count"),
            eval_count=(envelope or {}).get("eval_count"),
            raw_text=raw_text,
            error_code=error_code,
            error_detail=detail,
        )

    def clear_cache(self) -> None:
        self._cache.clear()


@dataclass
class OpenAICompatClient:
    """OpenAI-compatible chat client with the same auditable contract.

    Temporary substitution for the frozen local Ollama verifier (see
    artifacts/dev/DEVIATION_LOG.md). Same OllamaGenerationResult shape, same
    degradation discipline: never falls back to a different model, never
    retries malformed evidence, records prompt/response hashes and usage.
    """

    settings: Settings
    _cache: dict[str, OllamaGenerationResult] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.model = self.settings.llm_model or self.settings.ollama_model
        base = self.settings.llm_base_url or "http://localhost:8000/v1"
        self.chat_url = base.rstrip("/") + "/chat/completions"
        self.certificate_digest = f"openai-compat:{self.model}"
        self._api_key: str | None = None
        if self.settings.llm_api_key_env:
            self._api_key = os.getenv(self.settings.llm_api_key_env)

    def _cache_key(self, prompt: str) -> str:
        payload = {
            "api": "openai",
            "model": self.model,
            "prompt": prompt,
            "temperature": self.settings.ollama_temperature,
            "max_tokens": self.settings.llm_max_tokens,
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    async def generate_json(
        self,
        prompt: str,
        *,
        client: httpx.AsyncClient | None = None,
        retries: int = 4,
    ) -> OllamaGenerationResult:
        key = self._cache_key(prompt)
        cached = self._cache.get(key)
        if cached is not None:
            return cached.model_copy(update={"cache_hit": True})

        owns_client = client is None
        http_client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(90.0), follow_redirects=True, trust_env=True
        )
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Return exactly one JSON object and no markdown.",
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": self.settings.ollama_temperature,
            "max_tokens": self.settings.llm_max_tokens,
        }
        started = time.perf_counter()
        attempts = max(0, retries) + 1
        try:
            for attempt in range(attempts):
                try:
                    response = await http_client.post(
                        self.chat_url,
                        json=payload,
                        headers=headers,
                        timeout=httpx.Timeout(self.settings.llm_timeout_s),
                    )
                    # The gateway occasionally throttles bursts with 403/429;
                    # back off and retry like any other transport failure.
                    if response.status_code in {403, 429, 500} and attempt + 1 < attempts:
                        await asyncio.sleep(min(2.0 * (attempt + 1), 10.0))
                        continue
                    response.raise_for_status()
                    envelope = response.json()
                    message = (envelope.get("choices") or [{}])[0].get("message") or {}
                    raw_text = message.get("content")
                    usage = envelope.get("usage") or {}
                    eval_count = usage.get("completion_tokens")
                    if not isinstance(eval_count, int):
                        eval_count = None
                    if not isinstance(raw_text, str) or not raw_text.strip():
                        return self._degraded(prompt_hash, started, "missing_response_text", "empty completion")
                    raw_hash = hashlib.sha256(raw_text.encode("utf-8")).hexdigest()
                    try:
                        output = json.loads(raw_text)
                    except json.JSONDecodeError as exc:
                        return self._degraded(
                            prompt_hash, started, "malformed_json", str(exc),
                            raw_text=raw_text, raw_response_sha256=raw_hash, envelope={"model": self.model},
                        )
                    if not isinstance(output, dict):
                        return self._degraded(
                            prompt_hash, started, "json_not_object", "structured output must be a JSON object",
                            raw_text=raw_text, raw_response_sha256=raw_hash, envelope={"model": self.model},
                        )
                    result = OllamaGenerationResult(
                        ok=True,
                        model=self.model,
                        model_digest=self.certificate_digest,
                        prompt_sha256=prompt_hash,
                        raw_response_sha256=raw_hash,
                        duration_ms=(time.perf_counter() - started) * 1000,
                        prompt_eval_count=usage.get("prompt_tokens"),
                        eval_count=eval_count,
                        output=output,
                        raw_text=raw_text,
                    )
                    self._cache[key] = result
                    return result
                except (httpx.RequestError, httpx.TimeoutException) as exc:
                    if attempt + 1 < attempts:
                        continue
                    return self._degraded(prompt_hash, started, "transport_error", str(exc))
                except httpx.HTTPStatusError as exc:
                    return self._degraded(
                        prompt_hash, started, "http_error", f"HTTP {exc.response.status_code}"
                    )
                except ValueError as exc:
                    return self._degraded(prompt_hash, started, "invalid_envelope", str(exc))
            return self._degraded(prompt_hash, started, "retry_exhausted", "request retries exhausted")
        finally:
            if owns_client:
                await http_client.aclose()

    def _degraded(
        self,
        prompt_hash: str,
        started: float,
        error_code: str,
        detail: str,
        *,
        raw_text: str | None = None,
        raw_response_sha256: str | None = None,
        envelope: dict[str, Any] | None = None,
    ) -> OllamaGenerationResult:
        return OllamaGenerationResult(
            ok=False,
            model=(envelope or {}).get("model") or self.model,
            model_digest=self.certificate_digest,
            prompt_sha256=prompt_hash,
            raw_response_sha256=raw_response_sha256,
            duration_ms=(time.perf_counter() - started) * 1000,
            raw_text=raw_text,
            error_code=error_code,
            error_detail=detail,
        )

    def clear_cache(self) -> None:
        self._cache.clear()


def make_llm_client(settings: Settings) -> OllamaClient | OpenAICompatClient:
    """Select the configured verifier client; the choice is explicit in env."""

    if settings.llm_api == "openai":
        return OpenAICompatClient(settings)
    return OllamaClient(settings)
