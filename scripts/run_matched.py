"""Run B4-ABS, B5-GENERIC and R0-REFINE from one shared snapshot per query.

The shared stages (planner, retrieval, abstract verification) run once per query
and are saved under ``<out>/snapshots``. Each variant then continues from that
snapshot with identical inspection caps, so differences between arms come from
passage targeting. Search-wider is off unless requested, because it gives R0 an
action B5 does not have.

Resumable: existing snapshots are reused and finished (query, variant) pairs are
skipped. Use a new ``--out`` folder after any code, prompt or config change.

  python scripts/run_matched.py --set o3
  python scripts/run_matched.py --ids test-neg-01 --variants refine
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.service import run_configuration, run_search
from paperfinder.variants import SearchSnapshot, build_snapshot

QUERY_FILES = {
    "primary": "test_queries_primary.jsonl",
    "o3": "test_queries_o3.jsonl",
    "dev": "dev_queries.jsonl",
}
VARIANTS = ("baseline_abs", "generic_fulltext", "refine")


def load_queries(names: list[str]) -> dict[str, str]:
    queries: dict[str, str] = {}
    for name in names:
        path = ROOT / "data" / "queries" / QUERY_FILES[name]
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                queries[row["query_id"]] = row.get("query") or row.get("query_text")
    return queries


def done_pairs(manifest: Path) -> set[tuple[str, str]]:
    if not manifest.is_file():
        return set()
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line]
    return {(row["query_id"], row["variant"]) for row in rows}


async def run(args: argparse.Namespace) -> int:
    out = args.out.resolve()
    settings = dataclasses.replace(
        Settings.from_env(), artifact_dir=out, search_wider_enabled=args.search_wider
    )
    configuration = run_configuration(settings)
    config_path = out / "configuration.json"
    if config_path.is_file():
        if json.loads(config_path.read_text(encoding="utf-8")) != configuration:
            print(f"ABORT: configuration differs from {config_path}; use a new --out folder.")
            return 2
    else:
        out.mkdir(parents=True, exist_ok=True)
        config_path.write_text(json.dumps(configuration, indent=2), encoding="utf-8")

    queries = load_queries(args.set)
    if args.ids:
        queries = {qid: queries[qid] for qid in args.ids}
    manifest = out / "run_manifest.jsonl"
    finished = done_pairs(manifest)
    failures = 0
    for qid, query in queries.items():
        pending = [variant for variant in args.variants if (qid, variant) not in finished]
        if not pending:
            continue
        started = time.perf_counter()
        snapshot_path = out / "snapshots" / f"{qid}.json"
        if snapshot_path.is_file():
            snapshot = SearchSnapshot.model_validate_json(
                snapshot_path.read_text(encoding="utf-8")
            )
        else:
            snapshot = await build_snapshot(settings, query)
            if all(status.status == "failed" for status in snapshot.providers):
                print(f"{qid}: all providers failed; no snapshot saved")
                failures += 1
                continue
            snapshot_path.parent.mkdir(parents=True, exist_ok=True)
            snapshot_path.write_text(snapshot.model_dump_json(indent=1), encoding="utf-8")
        providers = {status.provider: status.status for status in snapshot.providers}
        print(
            f"{qid}: snapshot {snapshot.snapshot_id()} candidates={len(snapshot.papers)} "
            f"providers={providers} parse={snapshot.plan.parse_status} "
            f"({time.perf_counter() - started:.0f}s)",
            flush=True,
        )
        fulltext_cache: dict = {}
        for variant in pending:
            began = time.perf_counter()
            response = await run_search(
                settings,
                query,
                10,
                variant,
                snapshot=snapshot,
                fulltext_cache=fulltext_cache,
                extra={"query_id": qid},
            )
            row = {
                "query_id": qid,
                "variant": variant,
                "run_id": response.run_id,
                "snapshot_id": response.snapshot_id,
                "providers": providers,
                "inspection_seconds": round(time.perf_counter() - began, 1),
                "timestamp_utc": datetime.now(UTC).isoformat(),
            }
            with manifest.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(row) + "\n")
            print(f"  {variant}: {response.run_id} ({row['inspection_seconds']}s)", flush=True)
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Matched-work variant runs")
    parser.add_argument("--set", nargs="+", choices=sorted(QUERY_FILES), default=["o3"])
    parser.add_argument("--ids", nargs="*", help="restrict to these query ids")
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS))
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "v5" / "matched")
    parser.add_argument("--search-wider", action="store_true")
    return asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    sys.exit(main())
