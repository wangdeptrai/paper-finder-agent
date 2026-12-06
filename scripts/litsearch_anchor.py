"""External anchor on a sample of LitSearch (Ajith et al., EMNLP 2024).

Runs the agent's own retrieval stage (regex plan, sub-queries, OpenAlex and
Semantic Scholar, RRF fusion, retrieval priors) on sampled LitSearch queries and
scores Recall@5 / Recall@20 against the published gold papers, matched by
normalized title. LitSearch queries carry no exclusion, so the LLM verification
and inspection stages are not part of this anchor. The gold titles are resolved
through the Semantic Scholar batch endpoint (CorpusId).

Caveats: live APIs, not the benchmark's fixed 64k-paper corpus; title matching can
miss gold papers whose titles differ across sources, which lowers recall; the
sample is small. Published numbers use a different retrieval setup and corpus and
are context only.

  python scripts/litsearch_anchor.py --queries data/external/litsearch/queries.jsonl \
      --n 60 --seed 20261202 --out artifacts/v5/litsearch_anchor
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings  # noqa: E402
from paperfinder.query_plan import parse_query  # noqa: E402
from paperfinder.variants import retrieve_stage  # noqa: E402


def norm(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text)).strip()


def sample(rows: list[dict], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    groups: dict[str, list[dict]] = {}
    for row in rows:
        groups.setdefault(str(row["specificity"]), []).append(row)
    out = []
    for key, items in sorted(groups.items()):
        take = round(n * len(items) / len(rows))
        out += rng.sample(items, min(take, len(items)))
    return out


async def gold_titles(client: httpx.AsyncClient, settings: Settings, ids: list[int]) -> dict[int, str]:
    headers = {"x-api-key": settings.semantic_scholar_api_key} if settings.semantic_scholar_api_key else {}
    titles: dict[int, str] = {}
    for start in range(0, len(ids), 200):
        chunk = ids[start:start + 200]
        for attempt in range(5):
            resp = await client.post(
                "https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,corpusId",
                json={"ids": [f"CorpusId:{i}" for i in chunk]}, headers=headers, timeout=60,
            )
            if resp.status_code == 429:
                await asyncio.sleep(5 * (attempt + 1))
                continue
            resp.raise_for_status()
            for item in resp.json():
                if item and item.get("title"):
                    titles[int(item["corpusId"])] = item["title"]
            break
        else:
            raise SystemExit("Semantic Scholar kept returning 429 for the gold lookup")
    return titles


def recall(ranked: list[str], gold: list[str], k: int) -> float:
    top = set(ranked[:k])
    return sum(g in top for g in gold) / len(gold)


def bootstrap(values: list[float], seed: int = 7, n: int = 4000) -> list[float]:
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(values) for _ in values) / len(values) for _ in range(n))
    return [round(means[int(0.025 * n)], 3), round(means[int(0.975 * n) - 1], 3)]


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--n", type=int, default=60)
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.queries.read_text(encoding="utf-8").splitlines() if line.strip()]
    chosen = sample(rows, args.n, args.seed)
    settings = Settings.from_env()
    results = []
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as client:
        ids = sorted({int(i) for row in chosen for i in json.loads(row["corpusids"]) } if isinstance(chosen[0]["corpusids"], str) else {int(i) for row in chosen for i in row["corpusids"]})
        titles = await gold_titles(client, settings, ids)
        for index, row in enumerate(chosen, start=1):
            gold_ids = json.loads(row["corpusids"]) if isinstance(row["corpusids"], str) else row["corpusids"]
            gold = [norm(titles[int(i)]) for i in gold_ids if int(i) in titles]
            if not gold:
                results.append({"query": row["query"], "specificity": row["specificity"], "skipped": "gold titles unresolved"})
                continue
            plan = parse_query(row["query"])
            papers, providers, _raw, _warn = await retrieve_stage(settings, plan, client)
            ranked = [norm(p.title) for p in papers]
            results.append({
                "query": row["query"], "query_set": row["query_set"], "specificity": row["specificity"],
                "gold_n": len(gold), "gold_unresolved": len(gold_ids) - len(gold),
                "returned": len(ranked), "providers": {p.provider: p.status for p in providers},
                "recall@5": recall(ranked, gold, 5), "recall@20": recall(ranked, gold, 20),
                "hit@20": any(g in set(ranked[:20]) for g in gold),
            })
            print(json.dumps({"done": index, "of": len(chosen)}), flush=True)
    scored = [r for r in results if "skipped" not in r]
    summary: dict = {"n_sampled": len(chosen), "n_scored": len(scored), "seed": args.seed}
    for label, subset in (("all", scored), ("specificity_1", [r for r in scored if str(r["specificity"]) == "1"]),
                          ("specificity_0", [r for r in scored if str(r["specificity"]) == "0"])):
        if not subset:
            continue
        summary[label] = {"n": len(subset)}
        for m in ("recall@5", "recall@20"):
            vals = [r[m] for r in subset]
            summary[label][m] = {"mean": round(sum(vals) / len(vals), 3), "bootstrap_95": bootstrap(vals)}
        summary[label]["degraded_provider_queries"] = sum(
            any(s != "ok" for s in r["providers"].values()) for r in subset)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "per_query.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
