"""Re-run the 4 pilot queries with the current (optimized) pipeline.

Saves run artifacts through the same save path as the service so the
evaluation scripts can pick them up. Args: variant + list of query ids.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.artifacts import save_run
from paperfinder.config import Settings
from paperfinder.variants import run_variant_search

QUERIES = {
    "test-simple-01": "Methods for detecting hallucinations in large language model outputs",
    "test-neg-01": "Papers since 2023 on retrieving scientific papers for literature reviews, excluding methods that require relevance judgments or labeled training data",
    "test-neg-03": "Test-time scaling methods for language model reasoning that do not use external tools",
    "test-comp-02": "Retrieval-augmented generation for scientific question answering since 2023, excluding surveys and position papers",
}


def load_frozen_queries() -> dict[str, str]:
    """All frozen test queries (primary + O3), keyed by query_id."""

    frozen: dict[str, str] = {}
    for path in (ROOT / "data" / "queries").glob("test_queries_*.jsonl"):
        if path.name == "test_scholar_armB.jsonl":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            qid = row.get("query_id")
            qtext = row.get("query_text") or row.get("query")
            if qid and qtext:
                frozen[qid] = qtext
    return {**frozen, **QUERIES}


async def main() -> int:
    variant = sys.argv[1] if len(sys.argv) > 1 else "refine"
    frozen = load_frozen_queries()
    wanted = sys.argv[2:] or list(frozen)
    settings = Settings.from_env()
    for qid in wanted:
        query = frozen.get(qid) or QUERIES[qid]
        outcome = await run_variant_search(settings, query, 10, variant)
        run_id = save_run(settings.artifact_dir, {
            "run_id": f"pending_{qid}",
            "variant": variant,
            "query_id": qid,
            "budget_profile": "p0_default",
            "budgets": outcome.budgets,
            "response": {
                "variant": variant,
                "query_plan": outcome.plan.model_dump(),
                "papers": [p.model_dump(mode="json") for p in outcome.papers],
                "providers": [s.model_dump(mode="json") for s in outcome.providers],
                "action_trace": [t.model_dump(mode="json") for t in outcome.action_trace],
                "warnings": outcome.warnings,
                "budgets": outcome.budgets,
                "budget_profile": "p0_default",
            },
        })
        top = [f"{i+1}.{p.title[:60]}" for i, p in enumerate(outcome.papers[:5])]
        print(json.dumps({"run_id": run_id, "query_id": qid, "top5": top,
                          "warnings": outcome.warnings}, indent=1, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
