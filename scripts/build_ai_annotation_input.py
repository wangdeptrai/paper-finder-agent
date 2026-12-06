"""Build a blind, context-complete input file for independent AI annotators."""

from __future__ import annotations

import json
from pathlib import Path

from paperfinder.annotations import DevPair, DevQuery

ROOT = Path(__file__).resolve().parents[1]
QUERY_PATH = ROOT / "data" / "queries" / "dev_queries.jsonl"
PAIR_PATH = ROOT / "data" / "annotations" / "dev_pairs_unlabeled.jsonl"
MAP_PATH = ROOT / "artifacts" / "dev" / "pair_key_map.json"
CANDIDATE_DIR = ROOT / "artifacts" / "dev_candidates"
OUTPUT_PATH = ROOT / "data" / "annotations" / "dev_pairs_ai_input.jsonl"


def main() -> None:
    queries = {
        query.query_id: query
        for query in (
            DevQuery.model_validate_json(line)
            for line in QUERY_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    }
    pairs = [
        DevPair.model_validate_json(line)
        for line in PAIR_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    reverse_map = json.loads(MAP_PATH.read_text(encoding="utf-8"))
    candidates: dict[str, dict] = {}
    for path in CANDIDATE_DIR.glob("*.json"):
        payload = json.loads(path.read_text(encoding="utf-8"))
        for paper in payload.get("papers", []):
            candidates[paper["canonical_id"]] = paper

    records: list[dict] = []
    for pair in pairs:
        query = queries[pair.query_id]
        canonical_id = reverse_map[pair.paper_id]
        paper = candidates[canonical_id]
        fulltext = paper.get("fulltext") or {}
        records.append(
            {
                "query_id": pair.query_id,
                "query": query.query,
                "topical_intent": query.topical_intent,
                "paper_id": pair.paper_id,
                "title": pair.title,
                "abstract": pair.abstract,
                "metadata": {
                    "year": paper.get("year"),
                    "venue": paper.get("venue"),
                    "is_open_access": bool(fulltext.get("oa_url")),
                },
                "constraint": pair.constraint.model_dump(mode="json"),
                "fulltext_available": pair.fulltext_available,
                "source_hidden": True,
            }
        )

    OUTPUT_PATH.write_text(
        "\n".join(json.dumps(record, ensure_ascii=False, sort_keys=True) for record in records)
        + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"records": len(records), "output": str(OUTPUT_PATH)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
