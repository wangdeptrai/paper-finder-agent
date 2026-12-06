"""Paste-based recording of Asta and Google Scholar results (human collection).

  python scripts/collect_external.py prepare            # one text file per run
  python scripts/collect_external.py import             # files -> external_runs.jsonl

Fill each file under data/collection/v5/paste/ after running the exact query in
a normal browser. Nothing here contacts Asta or Scholar, and files that are
still empty are reported as missing rather than imported.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "collection" / "v5"
ARMS = {
    "asta": "Asta Find Papers",
    "scholar_A_natural": "Google Scholar (same text)",
    "scholar_B_keyword": "Google Scholar (frozen keyword query)",
}


def load_queries() -> list[dict]:
    path = ROOT / "data" / "queries" / "test_queries_primary.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def submitted_query_texts() -> dict[tuple[str, str], str]:
    texts = {
        (query["query_id"], arm): query["query"]
        for query in load_queries()
        for arm in ("asta", "scholar_A_natural")
    }
    path = ROOT / "data" / "queries" / "test_scholar_armB.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = json.loads(line)
            texts[(row["query_id"], row["arm"])] = row["reformulation"]
    return texts


def prepare(paste: Path) -> int:
    paste.mkdir(parents=True, exist_ok=True)
    created = 0
    texts = submitted_query_texts()
    for query in load_queries():
        for arm, label in ARMS.items():
            path = paste / f"{query['query_id']}__{arm}.txt"
            if path.exists():
                continue
            path.write_text(
                f"# System: {label}\n"
                f"# Query (paste exactly): {texts[(query['query_id'], arm)]}\n"
                "# Fill in the time you ran it, in UTC, e.g. 2026-11-30T08:15:00Z\n"
                "timestamp_utc: \n"
                "# Errors / CAPTCHA / fewer than 10 results (leave empty if none)\n"
                "errors: \n"
                "# Top 10, one per line, in rank order:  title | url | year\n",
                encoding="utf-8",
            )
            created += 1
    print(f"created {created} files in {paste}")
    return 0


def parse_file(path: Path) -> dict | None:
    query_id, arm = path.stem.split("__", 1)
    exact_query_text = submitted_query_texts()[(query_id, arm)]
    fields = {"timestamp_utc": "", "errors": "", "collected_by": "human", "source_url": ""}
    results: list[dict] = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, value = line.partition(":")
        if name in fields:
            fields[name] = value.strip()
            continue
        parts = [part.strip() for part in line.split("|")]
        year = parts[2] if len(parts) > 2 and parts[2].isdigit() else None
        results.append(
            {
                "rank": len(results) + 1,
                "title": parts[0],
                "url_or_id": parts[1] if len(parts) > 1 else "",
                "year": int(year) if year else None,
            }
        )
    if not results and not fields["errors"]:
        return None
    if not fields["timestamp_utc"]:
        raise ValueError(f"{path.name}: timestamp_utc is required")
    return {
        "query_id": query_id,
        "arm": arm,
        "exact_query_text": exact_query_text,
        **fields,
        "top10": results[:10],
        "fewer_than_10_results": len(results) < 10,
    }


def import_files(paste: Path, out: Path) -> int:
    records, empty = [], []
    for path in sorted(paste.glob("*__*.txt")):
        record = parse_file(path)
        if record is None:
            empty.append(path.stem)
        else:
            records.append(record)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8"
    )
    print(f"imported {len(records)} runs to {out}; still missing {len(empty)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Record external system results")
    parser.add_argument("action", choices=["prepare", "import"])
    parser.add_argument("--paste-dir", type=Path, default=BASE / "paste")
    parser.add_argument("--out", type=Path, default=BASE / "external_runs.jsonl")
    args = parser.parse_args()
    if args.action == "prepare":
        return prepare(args.paste_dir)
    return import_files(args.paste_dir, args.out)


if __name__ == "__main__":
    sys.exit(main())
