"""Run the exclusion inspector on real papers labeled as violating (exploratory).

In the end-to-end comparison most labeled violators were returned only by
external systems, so the agent never inspected them. This script removes the
retrieval step: it resolves each labeled violator, plus seeded control papers
from the same queries, to OpenAlex by exact normalized title and runs the
repository's own `inspect_candidate` with generic and refine targeting.

Labels are AI drafts (see the report). Controls are "not labeled violated",
which is not proof of no violation, so a flag on a control is not necessarily
a false alarm. Every flag's quote is saved for manual checking.

  python scripts/inspect_labeled_violators.py --out artifacts/v5/real_violators
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import re
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.fulltext import fetch_openalex_tei
from paperfinder.llm_client import OllamaClient
from paperfinder.providers import openalex_search
from paperfinder.query_plan import parse_query
from paperfinder.refine import inspect_candidate
from paperfinder.schemas import Constraint, ConstraintKind

CONTROLS = {"test-comp-01": 6, "test-comp-02": 12, "test-neg-01": 6}
SEED = 20261203


def norm(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


def select(primary: Path) -> list[dict]:
    pool = {x["pair_id"]: x for x in read_jsonl(primary / "pool_blinded_ready.jsonl")}
    violators, others = [], {q: [] for q in CONTROLS}
    for label in read_jsonl(primary / "ai_labels_extended.jsonl"):
        item = pool[label["pair_id"]]
        if item["query_id"] not in CONTROLS:
            continue
        kinds = {c["id"]: c["kind"] for c in item["constraints"]}
        violated = any(
            kinds.get(s["constraint_id"]) == "exclusion" and s["state"] == "VIOLATED"
            for s in label["states"]
        )
        if violated:
            violators.append({**item, "group": "violator"})
        elif label["topical_grade"] >= 2:
            others[item["query_id"]].append({**item, "group": "control"})
    rng = random.Random(SEED)
    for rows in others.values():
        rows.sort(key=lambda r: r["pair_id"])
        rng.shuffle(rows)
    return violators + [r for q in sorted(others) for r in others[q]]


async def run(primary: Path, out: Path) -> None:
    settings = Settings.from_env()
    ollama = OllamaClient(settings)
    rows, taken = [], {q: 0 for q in CONTROLS}
    out.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(timeout=settings.request_timeout_s, follow_redirects=True) as http:
        for item in select(primary):
            qid, group = item["query_id"], item["group"]
            if group == "control" and taken[qid] >= CONTROLS[qid]:
                continue
            found = await openalex_search(http, settings, re.sub(r"[^\w\s-]", " ", item["title"]))
            matches = [p for p in found.papers if norm(p.title) == norm(item["title"])]
            matches.sort(key=lambda p: not (p.fulltext and p.fulltext.tei_available))
            paper = matches[0] if matches else None
            fetch = await fetch_openalex_tei(http, settings, paper) if paper else None
            readable = bool(fetch and fetch.status == "ok" and fetch.passages)
            row = {"query_id": qid, "group": group, "title": item["title"],
                   "resolved": paper is not None, "readable": readable}
            if readable:
                if group == "control":
                    taken[qid] += 1
                plan = parse_query(item["query"])
                # Use the pool's own exclusion constraints when the regex plan has none.
                if not any(c.kind == ConstraintKind.EXCLUSION for c in plan.constraints):
                    plan.constraints.extend(
                        Constraint(id=c["id"], kind=ConstraintKind.EXCLUSION, text=c["text"])
                        for c in item["constraints"] if c["kind"] == "exclusion"
                    )
                row["exclusions"] = [c.text for c in plan.constraints if c.kind == ConstraintKind.EXCLUSION]
                for arm in ("generic", "refine"):
                    work = await inspect_candidate(
                        http, settings, ollama, paper, plan, targeting=arm,
                        max_passages=settings.max_passages_per_doc,
                        max_chars=settings.max_passage_chars_per_doc, max_calls=8,
                        fulltext_cache={paper.canonical_id: fetch},
                    )
                    row[arm] = {
                        "flagged": work.decisive_violation, "calls": work.model_calls,
                        "tokens": work.eval_tokens,
                        "certificates": [c.model_dump(mode="json") for c in work.certificates],
                    }
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("query_id", "group", "resolved", "readable")}
                             | {a: row[a]["flagged"] for a in ("generic", "refine") if a in row}), flush=True)
            (out / "rows.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
            )
    summary = {}
    for group in ("violator", "control"):
        rs = [r for r in rows if r["group"] == group]
        read = [r for r in rs if r["readable"]]
        summary[group] = {
            "attempted": len(rs), "resolved": sum(r["resolved"] for r in rs), "readable": len(read),
            "flagged_generic": sum(r["generic"]["flagged"] for r in read),
            "flagged_refine": sum(r["refine"]["flagged"] for r in read),
            "flagged_both": sum(r["generic"]["flagged"] and r["refine"]["flagged"] for r in read),
        }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary", type=Path, default=ROOT / "artifacts/v5/full_20261203/primary")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(run(args.primary, args.out))
