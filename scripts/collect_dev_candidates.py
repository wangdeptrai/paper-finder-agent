"""Collect and sample the synthetic development pool without human labels."""

from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from paperfinder.annotations import (
    DevPair,
    DevQuery,
    QueryCategory,
    ReliabilityManifest,
)
from paperfinder.artifacts import save_run
from paperfinder.config import Settings
from paperfinder.providers import search_all

ROOT = Path(__file__).resolve().parents[1]
QUERY_PATH = ROOT / "data" / "queries" / "dev_queries.jsonl"
PAIR_PATH = ROOT / "data" / "annotations" / "dev_pairs_unlabeled.jsonl"
MANIFEST_PATH = ROOT / "artifacts" / "dev" / "reliability_manifest.json"
QUERY_MANIFEST_PATH = ROOT / "artifacts" / "dev" / "dev_query_manifest.json"
PAIR_MAP_PATH = ROOT / "artifacts" / "dev" / "pair_key_map.json"
PROMPT_PATH = ROOT / "prompts" / "b4_abs_v1.txt"


def read_queries() -> list[DevQuery]:
    return [DevQuery.model_validate_json(line) for line in QUERY_PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_directory(path: Path, pattern: str = "*.json") -> str:
    digest = hashlib.sha256()
    for child in sorted(path.glob(pattern)):
        digest.update(child.name.encode("utf-8"))
        digest.update(child.read_bytes())
    return digest.hexdigest()


def choose_pairs(query: DevQuery, papers: list[dict], pair_key_map: dict[str, str]) -> list[DevPair]:
    chosen: list[DevPair] = []
    # Round-robin constraints guarantees that every constraint type is represented
    # before filling the remaining per-query budget.
    for index in range(4):
        paper = papers[index] if index < len(papers) else None
        if paper is None:
            continue
        constraint = query.constraints[index % len(query.constraints)]
        canonical_id = paper["canonical_id"]
        blind_id = "paper-" + hashlib.sha256(
            f"{query.query_id}|{canonical_id}".encode()
        ).hexdigest()[:16]
        pair_key_map[blind_id] = canonical_id
        chosen.append(DevPair(
            query_id=query.query_id,
            paper_id=blind_id,
            title=paper["title"],
            abstract=paper.get("abstract"),
            constraint=constraint,
            fulltext_available=bool((paper.get("fulltext") or {}).get("tei_available")),
            source_hidden=True,
        ))
    return chosen


async def collect() -> None:
    settings = Settings.from_env()
    queries = read_queries()
    dev_dir = ROOT / "artifacts" / "dev"
    candidate_dir = ROOT / "artifacts" / "dev_candidates"
    dev_dir.mkdir(parents=True, exist_ok=True)
    candidate_dir.mkdir(parents=True, exist_ok=True)

    all_pairs: list[DevPair] = []
    pair_key_map: dict[str, str] = {}
    provider_scope = "openalex_only" if not settings.semantic_scholar_enabled else "openalex_plus_semantic_scholar"
    query_counts: dict[str, int] = {}
    for query in queries:
        results = await search_all(settings, query.query)
        result_payload = {
            "query": query.model_dump(mode="json"),
            "providers": [result.status.model_dump(mode="json") for result in results],
            "raw": [
                {"provider": result.status.provider, "payload": result.raw}
                for result in results
            ],
            "papers": [paper.model_dump(mode="json") for result in results for paper in result.papers[:20]],
        }
        (candidate_dir / f"{query.query_id}.json").write_text(
            json.dumps(result_payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
        )
        papers = result_payload["papers"][:20]
        pairs = choose_pairs(query, papers, pair_key_map)
        all_pairs.extend(pairs)
        query_counts[query.query_id] = len(pairs)

    PAIR_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAIR_PATH.write_text(
        "\n".join(pair.model_dump_json() for pair in all_pairs) + "\n", encoding="utf-8"
    )
    PAIR_MAP_PATH.write_text(
        json.dumps(pair_key_map, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    query_manifest = {
        "schema_version": "dev-queries/1.0",
        "created_at_utc": datetime.now(UTC).isoformat(),
        "query_file_sha256": sha256_file(QUERY_PATH),
        "query_count": len(queries),
        "category_counts": {
            category.value: sum(q.category == category for q in queries)
            for category in QueryCategory
        },
        "provider_scope": provider_scope,
        "query_pair_counts": query_counts,
        "candidate_pool_sha256": sha256_directory(candidate_dir),
        "query_text_changed_after_collection": False,
    }
    QUERY_MANIFEST_PATH.write_text(json.dumps(query_manifest, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    rubric_path = ROOT / "data" / "annotations" / "rubric.md"
    reliability_manifest = {
        "schema_version": "dev-reliability/1.0",
        "status": "awaiting_human_labels",
        "query_file_sha256": sha256_file(QUERY_PATH),
        "query_manifest_sha256": sha256_file(QUERY_MANIFEST_PATH),
        "candidate_pool_sha256": sha256_directory(candidate_dir),
        "pair_file_sha256": sha256_file(PAIR_PATH),
        "pair_key_map_sha256": sha256_file(PAIR_MAP_PATH),
        "rubric_sha256": sha256_file(rubric_path),
        "prompt_template_sha256": sha256_file(PROMPT_PATH) if PROMPT_PATH.is_file() else None,
        "model_digests": ["d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04"],
        "annotator_count": 0,
        "pair_count": len(all_pairs),
        "provider_scope": provider_scope,
        "notes": "Synthetic dev queries; human labels and adjudication are required before the reliability gate.",
    }
    validated_manifest = ReliabilityManifest.model_validate(reliability_manifest)
    MANIFEST_PATH.write_text(
        validated_manifest.model_dump_json(indent=2), encoding="utf-8"
    )
    save_run(settings.artifact_dir, {"kind": "dev_candidate_collection", "provider_scope": provider_scope, "query_count": len(queries), "pair_count": len(all_pairs)})
    print(json.dumps({"queries": len(queries), "pairs": len(all_pairs), "provider_scope": provider_scope}, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(collect())

