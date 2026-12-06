"""AI annotator pass for the blinded test pool via the gateway model.

The pool has grown beyond what hand-judgment per item supports, so this
script runs the SAME rubric (data/annotations/rubric.md) through the
configured gateway LLM with the conservative policy. Output is an AI pass —
single-annotator self-consistency; owner review still required before any
metric is quoted as ground truth. The gateway is NOT a reliable verifier
(G6=NARROW), so every failed/ambiguous judgment falls back to UNKNOWN with
an explicit degraded marker.

Reads data/annotations/test_pool_missing.jsonl (unlabeled items) +
test_pool_labeling_input.jsonl (title/abstract/constraints).
Writes labels into data/annotations/test_pool_labels.jsonl (merged).
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.llm_client import make_llm_client

RUBRIC = """Topical relevance grade (0-3): 0 irrelevant; 1 marginal; 2 substantially relevant but not direct; 3 directly addresses the topical intent.
Positive constraint states: SUPPORTED (direct metadata/text evidence), CONTRADICTED, UNKNOWN (insufficient), UNREADABLE.
Exclusion constraint states: VIOLATED (a located passage shows the forbidden property is used), EXPLICITLY_EXCLUDED (author states it is not used), NO_VIOLATION_FOUND (inspected evidence shows no violation; unresolved, NOT satisfaction), UNKNOWN, UNREADABLE.
Evidence rule: every asserted semantic state MUST include an exact quote from the title or abstract. Absence of a keyword is never proof of an exclusion - use UNKNOWN. Be conservative: when unsure, answer UNKNOWN."""


def build_prompt(item: dict) -> str:
    constraints = "\n".join(
        f"- id={c['id']} kind={c['kind']} text: {c['text']}" for c in item["constraints"]
    )
    abstract = (item.get("abstract") or "(abstract unavailable)").strip()
    return f"""You are annotating search results for a paper-finder evaluation.

QUERY: {item.get('query') or item['query_id']}
TITLE: {item.get('title') or ''}
YEAR: {item.get('year')}
YEAR CANDIDATES: {item.get('year_candidates') or []}
VENUE: {item.get('venue') or '(unavailable)'}
ABSTRACT: {abstract}

CONSTRAINTS (return each constraint_id exactly, without the "id=" prefix):
{constraints}

{RUBRIC}

Return exactly one JSON object:
{{"topical_grade": <0-3>, "states": [{{"constraint_id": "<id>", "state": "<STATE>", "quote": "<exact quote from title/abstract, empty for metadata/year constraints>", "rationale": "<one sentence>"}}]}}
Include one state entry per constraint id. For metadata constraints use quote="" and
judge only from the relevant year or venue metadata. If year candidates conflict
across a cutoff or required metadata is missing, use UNKNOWN. A title or abstract
that does not mention a forbidden method is not proof that it is absent."""


async def annotate_one(client, item: dict) -> dict | None:
    response = await client.generate_json(build_prompt(item))
    if not response.ok or not response.output:
        return None
    output = response.output
    try:
        grade = int(output["topical_grade"])
        states = output["states"]
    except (KeyError, TypeError, ValueError):
        return None
    if not 0 <= grade <= 3 or not isinstance(states, list):
        return None
    cleaned = []
    for state in states:
        if not isinstance(state, dict) or "constraint_id" not in state or "state" not in state:
            continue
        cleaned.append({
            "constraint_id": str(state["constraint_id"]).removeprefix("id="),
            "state": str(state["state"]).lower(),
            "quote": str(state.get("quote") or ""),
            "source": "ai_pass",
            "rationale": str(state.get("rationale") or ""),
        })
    return {
        "pair_id": item["pair_id"],
        "query_id": item["query_id"],
        "annotator": f"gateway_{client.model}_pass1",
        "pass_no": 1,
        "topical_grade": max(0, min(3, grade)),
        "states": cleaned,
    }


async def main() -> int:
    settings = Settings.from_env()
    client = make_llm_client(settings)
    missing = [json.loads(l) for l in (ROOT / "data" / "annotations" / "test_pool_missing.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    labels_path = ROOT / "data" / "annotations" / "test_pool_labels.jsonl"
    labels = [json.loads(l) for l in labels_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    labeled_ids = {l["pair_id"] for l in labels}
    todo = [m for m in missing if m["pair_id"] not in labeled_ids]
    inputs = {
        json.loads(l)["pair_id"]: json.loads(l)
        for l in (ROOT / "data" / "annotations" / "test_pool_labeling_input.jsonl").read_text(encoding="utf-8").splitlines()
        if l.strip()
    }
    print(json.dumps({"to_annotate": len(todo), "model": client.model}), flush=True)

    ok, failed = 0, 0
    for item in todo:
        full = {**item, **(inputs.get(item["pair_id"]) or {})}
        label = await annotate_one(client, full)
        if label is None:
            # Degraded fallback: label with UNKNOWN states so the item is
            # never silently dropped from the pool.
            label = {
                "pair_id": item["pair_id"],
                "query_id": item["query_id"],
                "annotator": "gateway_degraded_fallback",
                "pass_no": 1,
                "topical_grade": 0,
                "degraded": True,
                "states": [
                    {"constraint_id": c["id"], "state": "unknown", "quote": "",
                     "source": "ai_pass", "rationale": "annotator call failed; unknown by policy"}
                    for c in full.get("constraints") or []
                ],
            }
            failed += 1
        else:
            ok += 1
        labels.append(label)
        if (ok + failed) % 10 == 0:
            print(json.dumps({"progress": ok + failed, "failed": failed}), flush=True)

    with labels_path.open("w", encoding="utf-8") as f:
        for row in labels:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps({"annotated_ok": ok, "degraded_fallback": failed, "total_labels": len(labels)}))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
