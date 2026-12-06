"""Export REFINE's full-text violation candidates for independent adjudication.

These are system predictions, never ground-truth labels. The export includes
their exact quotes and source locators so a reviewer can accept or reject each.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from canonicalize_pool import normalize_title

ROOT = Path(__file__).resolve().parents[1]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, default=ROOT / "artifacts/v5/matched/runs")
    parser.add_argument("--pool", type=Path, default=ROOT / "artifacts/v5/evaluation/pool_blinded.jsonl")
    parser.add_argument(
        "--out", type=Path,
        default=ROOT / "artifacts/v5/evaluation/violation_candidates_for_adjudication.jsonl",
    )
    args = parser.parse_args()
    pool = {
        (row["query_id"], normalize_title(row["title"])): row
        for row in load_jsonl(args.pool)
    }
    queries = {
        row["query_id"]: row
        for row in load_jsonl(ROOT / "data/queries/test_queries_o3.jsonl")
    }
    output: dict[tuple[str, str, str], dict] = {}
    for path in sorted(args.runs.glob("*.json")):
        artifact = json.loads(path.read_text(encoding="utf-8"))
        payload = artifact.get("payload") or {}
        if ((payload.get("response") or {}).get("variant")) != "refine":
            continue
        qid = payload.get("query_id")
        for hit in payload.get("decisive_exclusions") or []:
            if hit.get("state") != "violated":
                continue
            key = (qid, hit["canonical_id"], hit["constraint_id"])
            item = pool.get((qid, normalize_title(hit["title"])))
            constraint = next(
                (c for c in queries[qid]["constraints"] if c["id"] == hit["constraint_id"]),
                None,
            )
            locator = hit.get("locator") or {}
            output[key] = {
                "query_id": qid,
                "query": queries[qid]["query"],
                "pair_id": item["pair_id"] if item else None,
                "in_blinded_pool": item is not None,
                "title": hit["title"],
                "constraint_id": hit["constraint_id"],
                "constraint_text": constraint["text"] if constraint else "",
                "candidate_state": "violated",
                "quote": locator.get("quote") or "",
                "source_url": locator.get("source_url") or "",
                "tei_path": locator.get("tei_path") or "",
                "model_rationale": hit.get("rationale") or "",
                "origin_run_id": artifact.get("run_id"),
                "review_status": "needs_independent_adjudication",
            }
    rows = sorted(output.values(), key=lambda row: (row["query_id"], row["title"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    print(json.dumps({"candidates": len(rows), "in_pool": sum(r["in_blinded_pool"] for r in rows)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
