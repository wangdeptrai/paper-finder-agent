"""Canonicalize, dedup, and blind the evaluation pool (protocol section 6, T25/T26).

Reads external collection records and agent run artifacts, gives every paper one
identity per query (same paper under different provider ids collapses), and
writes a BLINDED annotation pool. Provenance (arm, rank, system flags) goes to
a separate key file so labeling cannot be biased by which system produced an
item.

Outputs (never overwrites the superseded pilot files under data/annotations):
  <out>/pool_blinded.jsonl           blinded items for annotation
  <out>/pool_key.json                private pair_id -> provenance map
  <out>/canonicalization_report.json counts, duplicates, missing arms

Only existing records are pooled; missing arms are reported, never imputed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOP_K = 10


def load_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def normalize_title(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def canonical_id(item: dict) -> str:
    """Stable identity: CorpusId/OpenAlex id when present, else title hash."""

    raw = str(item.get("url_or_id") or "")
    for prefix in ("https://api.semanticscholar.org/", "https://openalex.org/"):
        raw = raw.removeprefix(prefix)
    if raw.startswith(("CorpusId:", "W")) and re.match(r"^(CorpusId:)?\d+$|W\d+$", raw):
        return raw.lower() if raw.startswith("corpusid") else raw
    title = normalize_title(item.get("title") or "")
    if title:
        return "title:" + hashlib.sha256(title.encode("utf-8")).hexdigest()[:16]
    return "unknown:" + hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()[:12]


def pair_id(query_id: str, paper_canon: str) -> str:
    # Depends only on the query and the canonical paper id so labels survive
    # pool composition changes.
    payload = f"{query_id}|{paper_canon}"
    return "pair_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def load_queries() -> dict[str, dict]:
    queries: dict[str, dict] = {}
    for path in sorted((ROOT / "data" / "queries").glob("test_queries_*.jsonl")):
        for row in load_jsonl(path):
            if row.get("query_id") and row.get("query"):
                queries.setdefault(row["query_id"], row)
    return queries


def load_agent_runs(runs_dir: Path, queries: dict[str, dict]) -> list[dict]:
    """One record per (query, arm): the latest run artifact in ``runs_dir``."""

    by_text = {normalize_title(row["query"]): qid for qid, row in queries.items()}
    latest: dict[tuple[str, str], dict] = {}
    for path in sorted(runs_dir.glob("*.json")):
        artifact = json.loads(path.read_text(encoding="utf-8"))
        payload = artifact.get("payload") or {}
        response = payload.get("response") or {}
        variant = response.get("variant") or payload.get("variant")
        query = (response.get("query_plan") or {}).get("original_query") or ""
        qid = payload.get("query_id") or by_text.get(normalize_title(query))
        if not variant or not qid:
            continue
        top = []
        for rank, paper in enumerate((response.get("papers") or [])[:TOP_K], start=1):
            top.append(
                {
                    "rank": rank,
                    "title": paper.get("title") or "",
                    "year": paper.get("year"),
                    "venue": paper.get("venue"),
                    "abstract": paper.get("abstract"),
                    "url_or_id": paper.get("url") or paper.get("canonical_id") or "",
                    "certificates": paper.get("certificates") or [],
                }
            )
        record = {
            "query_id": qid,
            "arm": f"agent_{variant}",
            "run_id": artifact.get("run_id"),
            "top10": top,
            "flagged_titles": sorted(
                {
                    normalize_title(item["title"])
                    for item in payload.get("decisive_exclusions") or []
                    if item.get("state") == "violated"
                }
            ),
            "timestamp_utc": artifact.get("saved_at"),
        }
        key = (qid, record["arm"])
        previous = latest.get(key)
        if previous is None or (record["timestamp_utc"] or "") > (previous["timestamp_utc"] or ""):
            latest[key] = record
    return list(latest.values())


def select_external_records(records: list[dict], *, include_keyword: bool) -> list[dict]:
    """Keep the preregistered primary arms; add S-B only for sensitivity analysis."""

    return [
        record for record in records
        if not str(record.get("arm", "")).startswith("agent_")
        and (include_keyword or record.get("arm") != "scholar_B_keyword")
    ]


def build_pool(records: list[dict], queries: dict[str, dict], seed: int):
    """Pure pooling step: returns (blinded rows, key entries, report)."""

    arms_by_query: dict[str, dict[str, dict]] = {}
    for record in records:
        qid, arm = record.get("query_id"), record.get("arm")
        if not qid or not arm or not record.get("top10"):
            continue
        # The first record for an arm wins; callers pass agent runs first.
        arms_by_query.setdefault(qid, {}).setdefault(arm, record)

    blinded: list[dict] = []
    key_entries: list[dict] = []
    report: dict = {"queries": {}, "total_pairs": 0}
    for qid in sorted(arms_by_query):
        pool: dict[str, dict] = {}
        alias: dict[str, str] = {}  # title or provider id -> pooled identity
        placements: dict[str, dict[str, list[int]]] = {}
        years_by_identity: dict[str, set[int]] = {}
        for arm, record in sorted(arms_by_query[qid].items()):
            for item in sorted(record["top10"], key=lambda x: x["rank"]):
                title = normalize_title(item.get("title") or "")
                if not title:
                    continue
                own = canonical_id(item)
                identity = alias.get(f"t:{title}") or alias.get(f"i:{own}") or own
                alias.setdefault(f"t:{title}", identity)
                alias.setdefault(f"i:{own}", identity)
                stored = pool.setdefault(identity, dict(item))
                if isinstance(item.get("year"), int):
                    years_by_identity.setdefault(identity, set()).add(item["year"])
                for field in ("abstract", "year", "venue"):
                    if not stored.get(field) and item.get(field):
                        stored[field] = item[field]
                placements.setdefault(identity, {}).setdefault(arm, []).append(item["rank"])

        constraints = [
            {"id": c["id"], "kind": c["kind"], "text": c["text"]}
            for c in (queries.get(qid) or {}).get("constraints", [])
        ]
        ids = sorted(pool)
        random.Random(f"{seed}|{qid}").shuffle(ids)
        for position, identity in enumerate(ids, start=1):
            item = pool[identity]
            pid = pair_id(qid, identity)
            year_candidates = sorted(years_by_identity.get(identity, set()))
            blinded.append(
                {
                    "pair_id": pid,
                    "query_id": qid,
                    "query": (queries.get(qid) or {}).get("query"),
                    "constraints": constraints,
                    "blind_position": position,
                    "title": item.get("title"),
                    "year": year_candidates[0] if len(year_candidates) == 1 else None,
                    "year_candidates": year_candidates,
                    "venue": item.get("venue"),
                    "abstract": item.get("abstract"),
                    "url": item.get("url_or_id"),
                }
            )
            arms = placements[identity]
            title = normalize_title(item.get("title") or "")
            key_entries.append(
                {
                    "pair_id": pid,
                    "query_id": qid,
                    "canonical_id": identity,
                    "seen_in_arms": sorted(arms),
                    "best_rank_per_arm": {arm: min(ranks) for arm, ranks in arms.items()},
                    # Later copies of one paper inside a list earn no credit.
                    "duplicate_ranks_per_arm": {
                        arm: sorted(ranks)[1:] for arm, ranks in arms.items() if len(ranks) > 1
                    },
                    # Violations the system itself reported (agent arms only).
                    "flagged_violated_by_arm": {
                        arm: title in set(record.get("flagged_titles") or [])
                        for arm, record in arms_by_query[qid].items()
                        if arm.startswith("agent_")
                    },
                }
            )
        report["queries"][qid] = {
            "arms": {arm: len(r["top10"]) for arm, r in sorted(arms_by_query[qid].items())},
            "unique_papers": len(pool),
            "duplicates_within_arm": sum(
                len(ranks) - 1 for arms in placements.values() for ranks in arms.values()
            ),
            "year_conflicts": sum(len(years) > 1 for years in years_by_identity.values()),
        }
        report["total_pairs"] += len(pool)
    return blinded, key_entries, report


def main() -> int:
    parser = argparse.ArgumentParser(description="Canonicalize and blind the test pool")
    parser.add_argument(
        "--external-runs",
        type=Path,
        default=ROOT / "data" / "collection" / "v5" / "external_runs.jsonl",
    )
    parser.add_argument(
        "--runs-dir", type=Path, default=ROOT / "artifacts" / "v5" / "matched" / "runs"
    )
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "v5" / "evaluation")
    parser.add_argument("--seed", type=int, default=20261126, help="fixed blinded-order seed")
    parser.add_argument(
        "--include-scholar-b", action="store_true",
        help="extend the primary pool for the separate keyword-query sensitivity analysis",
    )
    args = parser.parse_args()

    queries = load_queries()
    agent = load_agent_runs(args.runs_dir, queries)
    external = load_jsonl(args.external_runs) if args.external_runs.is_file() else []
    # Agent arms come only from run artifacts, never from mirrored copies.
    external = select_external_records(external, include_keyword=args.include_scholar_b)
    if not agent and not external:
        print("REFUSING: no run records found")
        return 1
    blinded, key_entries, report = build_pool(agent + external, queries, args.seed)

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pool_blinded.jsonl").write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in blinded), encoding="utf-8"
    )
    (args.out / "pool_key.json").write_text(
        json.dumps(key_entries, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (args.out / "canonicalization_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"pairs": report["total_pairs"], "queries": len(report["queries"])}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
