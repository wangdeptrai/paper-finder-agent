"""Shared HTTP client factory: honors corporate proxy env and TLS policy."""

from __future__ import annotations

import asyncio
import re
import time
import weakref

import httpx

from .config import Settings


def http_client(settings: Settings, *, timeout: float | None = None) -> httpx.AsyncClient:
    """One async client honoring env proxies and the declared TLS policy.

    ``trust_env=True`` (httpx default) picks up HTTP(S)_PROXY variables, and
    ``verify`` follows PAPERFINDER_VERIFY_TLS so a TLS-intercepting corporate
    proxy is a declared configuration, never a silent bypass.
    """

    return httpx.AsyncClient(
        timeout=httpx.Timeout(timeout or settings.request_timeout_s),
        follow_redirects=True,
        trust_env=True,
        verify=settings.verify_tls,
    )


_SECRET_PARAM = re.compile(r"((?:api_key|apikey|key|token)=)[^&\s'\"]+", re.IGNORECASE)
_RETRYABLE = frozenset({429, 500, 502, 503, 504})


def redact(text: str) -> str:
    """Strip credential query parameters before text reaches an artifact."""

    return _SECRET_PARAM.sub(r"\1***", text)


class RateLimiter:
    """At most one request start per ``interval`` seconds, per event loop."""

    def __init__(self, interval: float) -> None:
        self.interval = interval
        self._state: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()

    async def wait(self) -> None:
        loop = asyncio.get_running_loop()
        state = self._state.setdefault(loop, {"lock": asyncio.Lock(), "last": 0.0})
        async with state["lock"]:
            delay = state["last"] + self.interval - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            state["last"] = time.monotonic()


async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    *,
    params: dict,
    headers: dict,
    limiter: RateLimiter | None = None,
    attempts: int = 4,
) -> tuple[httpx.Response, int]:
    """GET with bounded backoff on 429/5xx; returns (response, attempts made)."""

    for attempt in range(1, attempts + 1):
        if limiter is not None:
            await limiter.wait()
        response = await client.get(url, params=params, headers=headers)
        if response.status_code not in _RETRYABLE or attempt == attempts:
            return response, attempt
        try:
            retry_after = float(response.headers.get("Retry-After", ""))
        except ValueError:
            retry_after = 2.0**attempt
        await asyncio.sleep(min(max(retry_after, 0.0), 10.0))
    raise AssertionError("unreachable")
