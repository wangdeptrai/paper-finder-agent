"""Minimal, non-downloading Ollama health and model-inventory client."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from .config import Settings


@dataclass(frozen=True)
class LocalModelStatus:
    available: bool
    configured_model: str
    installed_models: tuple[str, ...] = ()
    detail: str | None = None


async def inspect_ollama(client: httpx.AsyncClient, settings: Settings) -> LocalModelStatus:
    try:
        response = await client.get(f"{settings.ollama_base_url}/api/tags")
        response.raise_for_status()
        payload = response.json()
        names = tuple(model["name"] for model in payload.get("models", []) if model.get("name"))
        return LocalModelStatus(
            available=True,
            configured_model=settings.ollama_model,
            installed_models=names,
        )
    except (httpx.HTTPError, ValueError) as exc:
        return LocalModelStatus(
            available=False,
            configured_model=settings.ollama_model,
            detail=str(exc),
        )
