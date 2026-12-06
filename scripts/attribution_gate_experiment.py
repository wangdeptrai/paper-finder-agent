"""Post-hoc attribution check on quotes flagged as violations (exploratory).

Designed AFTER seeing that refine flags quotes about other people's work. It
asks one more question about a flagged sentence: do this paper's authors say
they use the excluded concept themselves? It is not wired into the service.

Two inputs: the real flagged quotes from `inspect_labeled_violators.py`
(`reading` is the assistant's judgment of the quote, not a human label), and
hand-written own-use / mention-only sentences for the planted concepts.

  python scripts/attribution_gate_experiment.py --out artifacts/v5/attribution_gate
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from planted_violator_experiment import CASES

from paperfinder.config import Settings
from paperfinder.llm_client import OllamaClient

PROMPT = """You check one sentence taken from a research paper.
Paper title: {title}
Excluded concept: {concept}
Sentence: "{sentence}"

Question: does this sentence state that the authors of THIS paper use the excluded concept in their own method or study?
- "own_use": the authors say they themselves use it.
- "not_own_use": it describes other people's work, a survey of others, a dataset, a negation, or something else.
Reply with JSON only: {{"answer": "own_use"}} or {{"answer": "not_own_use"}}"""

OWN = [
    "To build the final model we rely on {c}.",
    "The second stage of our approach is driven by {c}.",
    "In all reported runs, {c} supplies the main training signal for our system.",
    "We extend our pipeline with {c} to improve the ranking.",
]
OTHER = [
    "Prior systems depend on {c}, which makes them hard to deploy.",
    "Several surveyed approaches adopt {c} to improve results.",
    "Unlike these baselines, our method avoids {c} entirely.",
    "Smith et al. showed that {c} can be effective for this task.",
]
# Index of each flag in printing order -> does the quote show the paper's own use?
READING = {1: True, 2: True, 3: True, 4: True, 5: False, 6: False,
           7: True, 8: False, 9: False, 10: False, 11: False, 12: False}


def real_flags(path: Path) -> list[dict]:
    items = []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        for arm in ("generic", "refine"):
            if arm not in row or not row[arm]["flagged"]:
                continue
            cert = next(c for c in row[arm]["certificates"] if c["state"].lower() == "violated")
            quote = cert.get("quote") or (cert.get("locator") or {}).get("quote")
            items.append({"set": "real", "arm": arm, "group": row["group"], "title": row["title"],
                          "concept": row["exclusions"][0], "sentence": quote,
                          "own": READING[len(items) + 1]})
    if len(items) != len(READING):
        raise SystemExit("flag list changed; the manual reading no longer applies")
    return items


async def run(rows_path: Path, out: Path) -> None:
    settings = Settings.from_env()
    client = OllamaClient(settings)
    items = real_flags(rows_path)
    for topic, concept in CASES:
        for own, templates in ((True, OWN), (False, OTHER)):
            items += [{"set": "written", "title": f"A study of {topic}", "concept": concept,
                       "sentence": t.format(c=concept), "own": own, "template": i}
                      for i, t in enumerate(templates)]
    async with httpx.AsyncClient(timeout=settings.request_timeout_s) as http:
        for item in items:
            result = await client.generate_json(PROMPT.format(**item), client=http)
            item["answer"] = (result.output or {}).get("answer") if result.ok else None
    summary = {}
    for name in ("real", "written"):
        for own in (True, False):
            rs = [i for i in items if i["set"] == name and i["own"] is own]
            summary[f"{name}/{'own_use' if own else 'not_own_use'}"] = {
                "n": len(rs), "kept": sum(i["answer"] == "own_use" for i in rs),
                "no_answer": sum(i["answer"] not in ("own_use", "not_own_use") for i in rs),
            }
    out.mkdir(parents=True, exist_ok=True)
    (out / "rows.jsonl").write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    for i in items:
        if i["set"] == "real":
            print(i["arm"], i["group"], i["own"], i["answer"], i["title"][:50].encode("ascii", "replace"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=Path, default=ROOT / "artifacts/v5/real_violators/rows.jsonl")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(run(args.rows, args.out))
