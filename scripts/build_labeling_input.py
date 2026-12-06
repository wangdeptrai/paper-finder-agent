"""Build the labeling input for the blinded test pool.

Joins blinded rows with abstracts (CorpusId items via pool_abstracts.json,
agent/OpenAlex items from run artifacts) and the per-query constraints from
the frozen query files. Annotators see only title/abstract/queries — never
provenance.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def load_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    key = json.loads((ROOT / "artifacts" / "evaluation" / "pool_key.json").read_text(encoding="utf-8"))
    abstracts = json.loads((ROOT / "artifacts" / "evaluation" / "pool_abstracts.json").read_text(encoding="utf-8"))
    blinded = {r["pair_id"]: r for r in load_jsonl(ROOT / "data" / "annotations" / "test_pool_blinded.jsonl")}

    # Agent-run abstracts by canonical_id (oa:W...), also indexed by bare W-id
    # because pool_key canonical ids drop the prefix.
    agent_abstracts: dict[str, str] = {}
    for path in sorted((ROOT / "artifacts" / "runs").glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        response = (payload.get("payload") or {}).get("response") or {}
        for paper in response.get("papers") or []:
            canon = paper.get("canonical_id") or ""
            if paper.get("abstract"):
                agent_abstracts.setdefault(canon, paper["abstract"])

    # Frozen constraints per query.
    constraints: dict[str, list[dict]] = {}
    for path in (ROOT / "data" / "queries").glob("test_queries_*.jsonl"):
        for row in load_jsonl(path):
            qid = row.get("query_id")
            if qid:
                constraints[qid] = row.get("constraints") or []

    rows_out = []
    for entry in key:
        canon = entry["canonical_id"]
        abstract = None
        if canon.startswith("CorpusId:"):
            abstract = abstracts.get(canon.split("CorpusId:")[1])
        elif canon.startswith(("oa:", "s2:")):
            abstract = agent_abstracts.get(canon)
        if not abstract and re.match(r"^W\d+$", canon):
            # Pool abstracts from the OpenAlex fetch are keyed by bare W-id.
            abstract = abstracts.get(canon) or agent_abstracts.get("oa:" + canon)
        rows_out.append({
            "pair_id": entry["pair_id"],
            "query_id": entry["query_id"],
            "title": (blinded.get(entry["pair_id"]) or {}).get("title"),
            "year": (blinded.get(entry["pair_id"]) or {}).get("year"),
            "abstract": abstract,
            "constraints": constraints.get(entry["query_id"], []),
        })

    with (ROOT / "data" / "annotations" / "test_pool_labeling_input.jsonl").open("w", encoding="utf-8") as f:
        for row in rows_out:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with_abs = sum(1 for r in rows_out if r["abstract"])
    print(json.dumps({"rows": len(rows_out), "with_abstract": with_abs}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
