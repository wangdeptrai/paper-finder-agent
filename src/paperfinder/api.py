from __future__ import annotations

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException

from .artifacts import load_run
from .config import Settings
from .local_model import inspect_ollama
from .schemas import SearchRequest, SearchResponse
from .service import run_search

settings = Settings.from_env()
app = FastAPI(title="PaperFinder", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, object]:
    async with httpx.AsyncClient(timeout=3) as client:
        status = await inspect_ollama(client, settings)
    if settings.llm_api != "ollama":
        local_llm = "not_used"
    elif not status.available:
        local_llm = "unavailable"
    elif status.configured_model not in status.installed_models:
        local_llm = "model_missing"
    else:
        local_llm = "ok"
    return {
        "status": "ok",
        "service": "paperfinder",
        "local_llm": local_llm,
        "artifact_dir": str(settings.artifact_dir),
    }


@app.post("/v1/search", response_model=SearchResponse)
async def search(request: SearchRequest) -> SearchResponse:
    return await run_search(settings, request.query, request.limit, request.variant)


@app.get("/v1/system/local-model")
async def local_model_status() -> dict[str, object]:
    """Report the runner inventory without downloading or loading a model."""
    async with httpx.AsyncClient(timeout=3) as client:
        status = await inspect_ollama(client, settings)
    return {
        "available": status.available,
        "configured_model": status.configured_model,
        "installed_models": status.installed_models,
        "detail": status.detail,
    }


@app.get("/v1/replay/{run_id}")
async def replay(run_id: str) -> dict[str, object]:
    artifact = load_run(settings.artifact_dir, run_id)
    if artifact is None:
        raise HTTPException(status_code=404, detail="run artifact not found")
    return artifact


def main() -> None:
    uvicorn.run("paperfinder.api:app", host="127.0.0.1", port=8000, reload=False)


if __name__ == "__main__":
    main()

