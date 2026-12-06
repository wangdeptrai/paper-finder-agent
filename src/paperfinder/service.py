from __future__ import annotations

import hashlib
from pathlib import Path

from .artifacts import save_run
from .config import Settings
from .llm_client import make_llm_client
from .schemas import RunVariant, SearchResponse
from .variants import SearchSnapshot, run_variant_search

BUDGET_PROFILE = "p1_matched"


def source_sha256() -> str:
    """One digest over the package sources: which code produced a run."""

    digest = hashlib.sha256()
    for path in sorted(Path(__file__).resolve().parent.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()


def run_configuration(settings: Settings) -> dict[str, object]:
    """Everything needed to say which verifier and prompts produced a run."""

    client = make_llm_client(settings)
    prompts = Path(__file__).resolve().parents[2] / "prompts"
    return {
        "verifier": {
            "api": settings.llm_api,
            "model": getattr(client, "model", settings.ollama_model),
            "digest": client.certificate_digest,
            "think": settings.llm_think,
            "num_ctx": settings.ollama_num_ctx,
            "num_predict": settings.ollama_num_predict,
            "temperature": settings.ollama_temperature,
        },
        "planner": settings.planner,
        "search_wider_enabled": settings.search_wider_enabled,
        "refine_top_k": settings.refine_top_k,
        "abstract_verify_top_n": settings.abstract_verify_top_n,
        "semantic_scholar_enabled": settings.semantic_scholar_enabled,
        "budgets": {
            "max_fulltexts": settings.max_fulltexts_per_run,
            "max_inspection_calls": settings.max_inspection_calls_per_run,
            "max_inspection_tokens": settings.max_inspection_tokens_per_run,
            "max_passages_per_doc": settings.max_passages_per_doc,
            "max_passage_chars_per_doc": settings.max_passage_chars_per_doc,
        },
        "source_sha256": source_sha256(),
        "prompt_sha256": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(prompts.glob("*.txt"))
        },
    }


async def run_search(
    settings: Settings,
    query: str,
    limit: int,
    variant: RunVariant = "baseline_abs",
    *,
    snapshot: SearchSnapshot | None = None,
    fulltext_cache: dict | None = None,
    extra: dict[str, object] | None = None,
) -> SearchResponse:
    outcome = await run_variant_search(
        settings, query, limit, variant, snapshot=snapshot, fulltext_cache=fulltext_cache
    )
    warnings = list(outcome.warnings)
    warnings.extend(
        [
            "Absence of a keyword is never treated as proof that an exclusion is satisfied.",
            "NO_VIOLATION_FOUND and UNREADABLE map to user-visible UNKNOWN.",
        ]
    )
    provisional = SearchResponse(
        run_id="pending",
        query_plan=outcome.plan,
        papers=outcome.papers,
        providers=outcome.providers,
        warnings=warnings,
        replay_url="pending",
        snapshot_id=outcome.snapshot_id,
        variant=variant,
        budget_profile=BUDGET_PROFILE,
        action_trace=outcome.action_trace,
    )
    run_id = save_run(
        settings.artifact_dir,
        {
            "variant": variant,
            "budget_profile": BUDGET_PROFILE,
            "snapshot_id": outcome.snapshot_id,
            "configuration": run_configuration(settings),
            "budgets": outcome.budgets,
            "decisive_exclusions": outcome.decisive_exclusions,
            **(extra or {}),
            "response": provisional.model_dump(mode="json"),
            "raw_provider_payloads": outcome.raw_provider_payloads,
        },
    )
    return provisional.model_copy(update={"run_id": run_id, "replay_url": f"/v1/replay/{run_id}"})
