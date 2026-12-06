"""Pre-register the final run configuration (T23) before external collection.

Hashes and freezes every experimental degree of freedom: query files, prompts,
model digests, provider mode, retrieval variants, matched-work budgets, gate
thresholds, rubric, and metric code. The frozen manifest is the reference for
any later deviation entry.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings

ART = ROOT / "artifacts" / "dev"


def sha256_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def main() -> int:
    settings = Settings.from_env()
    files = {
        "queries_primary": "data/queries/test_queries_primary.jsonl",
        "queries_o3": "data/queries/test_queries_o3.jsonl",
        "queries_scholar_armB": "data/queries/test_scholar_armB.jsonl",
        "known_items": "data/queries/test_known_items.json",
        "queries_dev": "data/queries/dev_queries.jsonl",
        "prompt_b4_abs": "prompts/b4_abs_v1.txt",
        "prompt_ft_exclusion": "prompts/ft_exclusion_v1.txt",
        "rubric": "data/annotations/rubric.md",
        "evaluation_protocol": "../docs/evaluation_protocol_v1.md",
    }
    hashed = {key: sha256_file(ROOT / rel) for key, rel in files.items()}
    missing = [key for key, digest in hashed.items() if digest is None]
    if missing:
        print(f"ABORT: missing frozen files: {missing}")
        return 2

    manifest = {
        "schema_version": "run-config/1.0",
        "frozen_at": "2026-11-25",
        "file_hashes": hashed,
        "provider_mode": {
            "semantic_scholar_enabled": settings.semantic_scholar_enabled,
            "openalex_only_fallback_declared": True,
        },
        "retrieval_variant": {
            "baseline": "R1: S2 + OpenAlex lexical + RRF (S2 disabled today: OpenAlex-only)",
            "declared_fallback": "OpenAlex-only with degraded flag when S2 unavailable",
        },
        "run_variants": ["baseline_abs", "generic_fulltext", "refine"],
        "budget_profile": {
            "name": "p0_default",
            "refine_top_k": settings.refine_top_k,
            "max_fulltexts_per_run": settings.max_fulltexts_per_run,
            "max_model_calls_per_run": settings.max_model_calls_per_run,
            "max_passages_per_doc": settings.max_passages_per_doc,
            "max_passage_chars_per_doc": settings.max_passage_chars_per_doc,
            "max_eval_tokens_per_run": settings.max_eval_tokens_per_run,
            "max_search_wider_candidates": settings.max_search_wider_candidates,
        },
        "verifier_config": {
            "frozen_local_model": {
                "name": settings.ollama_model,
                "digest": settings.ollama_model_digest,
                "num_ctx": settings.ollama_num_ctx,
                "num_predict": settings.ollama_num_predict,
                "temperature": settings.ollama_temperature,
                "status": "pending local run (DEV-2026-11-25-01)",
            },
            "gateway_deviation_models": [
                "Qwen/Qwen3.8-Flash-Next-FP8",
                "openai/gpt-oss-120b",
                "Qwen/Qwen3.5-122B-A10B-FP8",
            ],
            "gate_decision_assumption": "NARROW (preliminary; confirmatory O3 on deterministic metadata + human-audited exclusions)",
        },
        "reliability_gate_thresholds": {
            "json_validity_min": 0.95,
            "state_accuracy_min": 0.70,
            "asserted_locator_validity_min": 0.95,
            "unknown_rate_max": 0.60,
        },
        "external_collection_protocol": {
            "arms": ["asta", "scholar_A_natural", "scholar_B_keyword"],
            "same_day_window": "±2h when practical",
            "sentinel_queries": 5,
            "record_fields": [
                "query_id", "exact_query_text", "arm", "timestamp_utc", "locale",
                "top10_titles", "ids_or_urls", "errors", "screenshots",
            ],
        },
        "annotation_plan": {
            "topical_scale": "0-3 independent of constraints",
            "states": "per protocol §5",
            "annotators_available": 1,
            "downgrade": "single-annotator labels are self-consistency, not IAA",
        },
        "analysis_code": {
            "script": "scripts/analyze_evaluation.py",
            "status": "skeleton; refuses to emit numbers until frozen runs + labels exist",
        },
    }
    out = ART / "run_config_manifest.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"frozen: {out}")
    print(json.dumps({"file_hashes": {k: v[:16] + "…" for k, v in hashed.items()}}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
