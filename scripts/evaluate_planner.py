"""Measure the query planner on the DEVELOPMENT queries only.

Compares constraint presence by kind (metadata / positive / exclusion) between
the frozen dev annotations, the regex parser, and the local-model planner. Test
queries are deliberately not read: tuning on them would leak the test set.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.llm_client import make_llm_client
from paperfinder.net import http_client
from paperfinder.planner import plan_query
from paperfinder.query_plan import parse_query

OUT = ROOT / "artifacts" / "v5" / "planner_dev_eval.json"
KINDS = ("metadata", "positive", "exclusion")


def score(rows: list[dict], key: str) -> dict:
    result = {}
    for kind in KINDS:
        tp = sum(1 for r in rows if kind in r["gold"] and kind in r[key])
        fp = sum(1 for r in rows if kind not in r["gold"] and kind in r[key])
        fn = sum(1 for r in rows if kind in r["gold"] and kind not in r[key])
        result[kind] = {"tp": tp, "fp": fp, "fn": fn}
    return result


async def main() -> int:
    settings = Settings.from_env()
    llm = make_llm_client(settings)
    queries = [
        json.loads(line)
        for line in (ROOT / "data" / "queries" / "dev_queries.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    rows = []
    async with http_client(settings) as session:
        for item in queries:
            started = time.perf_counter()
            plan, work = await plan_query(llm, item["query"], http_client=session)
            rows.append(
                {
                    "query_id": item["query_id"],
                    "query": item["query"],
                    "gold": sorted({c["kind"] for c in item["constraints"]}),
                    "gold_constraints": [c["text"] for c in item["constraints"]],
                    "regex": sorted({c.kind.value for c in parse_query(item["query"]).constraints}),
                    "llm": sorted({c.kind.value for c in plan.constraints}),
                    "llm_constraints": [c.normalized_predicate for c in plan.constraints],
                    "parse_status": plan.parse_status,
                    "eval_tokens": work.eval_tokens,
                    "seconds": round(time.perf_counter() - started, 1),
                }
            )
            print(item["query_id"], rows[-1]["parse_status"], rows[-1]["llm_constraints"])
    summary = {
        "scope": "development queries only",
        "model": settings.ollama_model,
        "prompt_sha256_note": "see prompts/query_plan_v1.txt",
        "regex": score(rows, "regex"),
        "llm": score(rows, "llm"),
        "rows": rows,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"regex": summary["regex"], "llm": summary["llm"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
