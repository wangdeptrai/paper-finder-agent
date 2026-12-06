"""Fill missing blinded-pool abstracts from frozen same-query retrieval snapshots.

Only exact normalized title matches within the same query are accepted. The
source snapshot is recorded separately so the labeling sheet stays blinded.
"""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path


def normalize_title(title: str) -> str:
    text = unicodedata.normalize("NFKD", title).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def enrich(pool: list[dict], snapshots: Path) -> tuple[list[dict], list[dict]]:
    index: dict[tuple[str, str], dict[str, str]] = {}
    for path in sorted(snapshots.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for paper in data.get("papers") or []:
            abstract = paper.get("abstract") or ""
            title = normalize_title(paper.get("title") or "")
            if abstract and title:
                index.setdefault((path.stem, title), {})[abstract] = path.name

    output = []
    provenance = []
    for row in pool:
        item = dict(row)
        if not item.get("abstract"):
            key = (item["query_id"], normalize_title(item.get("title") or ""))
            candidates = index.get(key, {})
            if len(candidates) == 1:
                abstract, snapshot = next(iter(candidates.items()))
                item["abstract"] = abstract
                provenance.append({"pair_id": item["pair_id"], "snapshot": snapshot})
        output.append(item)
    return output, provenance


def merge_corpus_abstracts(
    pool: list[dict], key: list[dict], abstracts: dict[str, str | None]
) -> tuple[list[dict], list[dict]]:
    identities = {entry["pair_id"]: entry["canonical_id"] for entry in key}
    output = []
    provenance = []
    for row in pool:
        item = dict(row)
        canonical_id = identities.get(item["pair_id"], "")
        corpus_id = canonical_id.removeprefix("CorpusId:")
        if not item.get("abstract") and corpus_id != canonical_id:
            abstract = abstracts.get(corpus_id)
            if abstract:
                item["abstract"] = abstract
                provenance.append({"pair_id": item["pair_id"], "corpus_id": corpus_id})
        output.append(item)
    return output, provenance


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--snapshots", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--abstract-map", type=Path)
    args = parser.parse_args()
    if args.out.resolve() == args.pool.resolve():
        parser.error("--out must differ from --pool")
    pool = [
        json.loads(line)
        for line in args.pool.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    rows, provenance = enrich(pool, args.snapshots)
    if args.key and args.abstract_map:
        key = json.loads(args.key.read_text(encoding="utf-8"))
        abstracts = json.loads(args.abstract_map.read_text(encoding="utf-8"))
        rows, api_provenance = merge_corpus_abstracts(rows, key, abstracts)
        provenance.extend(api_provenance)
    elif args.key or args.abstract_map:
        parser.error("--key and --abstract-map must be supplied together")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.provenance.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    args.provenance.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "rows": len(rows),
        "with_abstract_before": sum(bool(row.get("abstract")) for row in pool),
        "with_abstract_after": sum(bool(row.get("abstract")) for row in rows),
        "filled": len(provenance),
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
