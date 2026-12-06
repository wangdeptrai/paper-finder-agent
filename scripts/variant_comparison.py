"""B4/B5/R0 matched-work comparison from the v2 pilot run artifacts."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "artifacts" / "runs"

QUERIES = {
    "test-simple-01": "Methods for detecting hallucinations",
    "test-neg-01": "retrieving scientific papers for literature reviews",
    "test-neg-03": "Test-time scaling methods",
    "test-comp-02": "Retrieval-augmented generation for scientific question answering",
}


def classify_query(query_text: str) -> str | None:
    for qid, marker in QUERIES.items():
        if marker.lower() in (query_text or "").lower():
            return qid
    return None


def main() -> int:
    rows = []
    for path in sorted(RUNS.glob("run_2026112[67]*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        response = (payload.get("payload") or {}).get("response") or payload.get("response") or {}
        variant = response.get("variant")
        if not variant or payload.get("saved_at", "").startswith("2026-11-25"):
            continue
        qid = classify_query((response.get("query_plan") or {}).get("original_query"))
        if not qid:
            continue
        # Budgets are saved next to the response, not inside it.
        budgets = (payload.get("payload") or {}).get("budgets") or {}
        papers = response.get("papers") or []
        decisive = Counter()
        for paper in papers:
            for cert in paper.get("certificates") or []:
                if cert["state"] in {"violated", "explicitly_excluded"}:
                    decisive[cert["state"]] += 1
        trace = Counter(t["action"] for t in response.get("action_trace") or [])
        rows.append({
            "query_id": qid,
            "variant": variant,
            "run_id": payload.get("run_id"),
            "model_calls": budgets.get("model_calls"),
            "eval_tokens": budgets.get("eval_tokens"),
            "fulltexts_opened": budgets.get("fulltexts_opened"),
            "passages_judged": budgets.get("passages_judged"),
            "decisive_violated": decisive.get("violated", 0),
            "decisive_excluded": decisive.get("explicitly_excluded", 0),
            "traces": dict(trace),
        })

    out = ROOT / "artifacts" / "v5" / "evaluation" / "legacy_variant_comparison.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    main()
