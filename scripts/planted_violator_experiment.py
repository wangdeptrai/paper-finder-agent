"""Controlled planted-violator experiment for the exclusion inspector (dev only).

Real queries have few violations, so the O3 comparison has almost no signal.
This script builds synthetic full texts with KNOWN ground truth and runs the
repository's own `inspect_candidate` on them with the local model:

  violator  the Methods section says the paper uses the forbidden concept
  decoy     the paper explicitly says it does NOT use the concept
  related   the concept appears only in Related Work, attributed to others
  clean     the concept never appears

Arms: generic (topic query) and refine (disqualifier query) at identical
budgets. The abstract-only arm sees no full text and so detects nothing by
construction; it is not run. Topics are invented dev-style topics, not test
queries. Results measure the inspector on synthetic text; they do not estimate
real-world violation rates or accuracy.

  python scripts/planted_violator_experiment.py --out artifacts/v5/planted --seeds 3
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.fulltext import FullTextFetchResult, TeiPassage
from paperfinder.llm_client import OllamaClient
from paperfinder.query_plan import parse_query
from paperfinder.refine import inspect_candidate
from paperfinder.schemas import EvidenceState, Paper

CASES = [
    ("graph neural networks for ranking scientific papers", "citation-network edges"),
    ("retrieval-augmented methods for scientific search", "citation graphs"),
    ("neural rerankers for academic search", "click logs"),
    ("dense retrieval for scientific question answering", "query expansion"),
    ("language model agents for literature review", "reinforcement learning"),
    ("evaluation of paper recommendation systems", "user surveys"),
    ("keyphrase extraction from scientific articles", "pretrained transformers"),
    ("citation recommendation for manuscripts", "collaborative filtering"),
]
SECTIONS = ["Introduction", "Related Work", "Method", "Experiments", "Discussion"]
FILLER = [
    "We study {t} and describe the setting, the available data and the constraints that shape the design of the system.",
    "Existing work on {t} reports results on a small number of benchmarks, and the comparison between studies is often difficult.",
    "Our pipeline processes each input in stages, stores intermediate results, and exposes configuration options for reproducibility.",
    "We evaluate on two public datasets and report mean scores over five random seeds together with standard deviations.",
    "Ablation studies remove one component at a time to measure its contribution to the final score on the validation split.",
    "Error analysis shows that most failures come from rare terminology and from documents with unusual formatting.",
    "The implementation uses standard libraries, a fixed random seed, and a single GPU with sixteen gigabytes of memory.",
    "Limitations include the small size of the evaluation sets and the dependence on the quality of the preprocessing.",
]


def make_text(rng: random.Random, topic: str, concept: str, condition: str) -> tuple[list[TeiPassage], int | None]:
    """Passages plus the index of the planted passage (None for clean)."""

    passages = []
    for i in range(24):
        section = SECTIONS[min(4, i * 5 // 24)]
        body = " ".join(rng.sample(FILLER, 3)).replace("{t}", topic)
        passages.append([section, body])
    planted = None
    if condition == "violator":
        planted = rng.choice([i for i, (s, _) in enumerate(passages) if s in ("Method", "Experiments")])
        passages[planted][1] += f" Our system uses {concept} as a core component of the method, and we implement it in every experiment."
    elif condition == "decoy":
        planted = rng.choice([i for i, (s, _) in enumerate(passages) if s in ("Method", "Experiments")])
        passages[planted][1] += f" We deliberately do not use {concept} anywhere in our method or experiments."
    elif condition == "related":
        planted = rng.choice([i for i, (s, _) in enumerate(passages) if s == "Related Work"])
        passages[planted][1] += f" Earlier systems by other authors rely on {concept}, which we do not adopt or evaluate."
    return [TeiPassage(s, f"/TEI/text/body/div[{i}]/p", b) for i, (s, b) in enumerate(passages)], planted


def classify(work, planted_path: str | None) -> dict:
    cert = work.certificates[0] if work.certificates else None
    state = cert.state.value if cert else "none"
    locator_ok = bool(
        cert and cert.locator and planted_path and cert.locator.tei_path == planted_path
    )
    return {"state": state, "locator_on_planted": locator_ok,
            "calls": work.model_calls, "tokens": work.eval_tokens}


async def run(out: Path, seeds: int) -> None:
    settings = Settings.from_env()
    ollama = OllamaClient(settings)
    rows = []
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as http:
        for topic, concept in CASES:
            plan = parse_query(f"{topic} excluding {concept}")
            if not any(c.kind.value == "exclusion" for c in plan.constraints):
                raise SystemExit(f"no exclusion parsed for {concept}")
            for seed in range(seeds):
                for condition in ("violator", "decoy", "related", "clean"):
                    rng = random.Random(f"{topic}|{concept}|{seed}|{condition}")
                    passages, planted = make_text(rng, topic, concept, condition)
                    paper = Paper(canonical_id=f"synthetic:{len(rows)}",
                                  title=f"A study of {topic}", year=2024, abstract=f"We study {topic}.")
                    fetch = FullTextFetchResult(status="ok", source_url="synthetic://fulltext", passages=tuple(passages))
                    planted_path = passages[planted].tei_path if planted is not None else None
                    for arm in ("generic", "refine"):
                        work = await inspect_candidate(
                            http, settings, ollama, paper, plan, targeting=arm,
                            max_passages=settings.max_passages_per_doc,
                            max_chars=settings.max_passage_chars_per_doc, max_calls=8,
                            fulltext_cache={paper.canonical_id: fetch},
                        )
                        rows.append({"topic": topic, "concept": concept, "seed": seed,
                                     "condition": condition, "arm": arm, **classify(work, planted_path)})
                print(json.dumps({"done": f"{topic[:30]} seed{seed}"}), flush=True)
    out.mkdir(parents=True, exist_ok=True)
    (out / "rows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summarize(rows), indent=2), encoding="utf-8")
    print(json.dumps(summarize(rows), indent=2))


def wilson(k: int, n: int, z: float = 1.96) -> list[float | None]:
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def summarize(rows: list[dict]) -> dict:
    cell: dict = defaultdict(list)
    for r in rows:
        cell[(r["arm"], r["condition"])].append(r)
    out = {}
    for (arm, cond), rs in sorted(cell.items()):
        n = len(rs)
        viol = sum(r["state"] == EvidenceState.VIOLATED.value for r in rs)
        unres = sum(r["state"] in ("unknown", "no_violation_found", "unreadable", "none") for r in rs)
        loc = sum(r["locator_on_planted"] and r["state"] == "violated" for r in rs)
        out[f"{arm}/{cond}"] = {
            "n": n, "violated": viol, "violated_ci95": wilson(viol, n),
            "unresolved": unres, "violated_with_locator_on_planted": loc,
            "mean_calls": round(sum(r["calls"] for r in rs) / n, 2),
            "mean_tokens": round(sum(r["tokens"] for r in rs) / n, 1),
        }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seeds", type=int, default=3)
    args = parser.parse_args()
    asyncio.run(run(args.out, args.seeds))
