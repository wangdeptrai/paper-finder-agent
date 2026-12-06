"""Enrich pool_key entries with abstracts from the Semantic Scholar batch API.

Only CorpusId items are enriched (that is what Asta returns). OpenAlex-only
agent items keep the abstracts already present in their run artifacts. Fails
soft: items without an abstract stay without one and the report says so.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY_PATH = ROOT / "artifacts" / "evaluation" / "pool_key.json"
OUT_PATH = ROOT / "artifacts" / "evaluation" / "pool_abstracts.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--key", type=Path, default=KEY_PATH)
    parser.add_argument("--out", type=Path, default=OUT_PATH)
    parser.add_argument("--only-corpus", action="store_true")
    args = parser.parse_args()
    key = json.loads(args.key.read_text(encoding="utf-8"))
    corpus_ids = sorted({
        e["canonical_id"].split("CorpusId:")[1]
        for e in key
        if e["canonical_id"].startswith("CorpusId:")
    })
    print(f"corpus ids to fetch: {len(corpus_ids)}")

    api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY")
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key

    abstracts: dict[str, str | None] = {}

    def fetch(url: str, body: bytes | None, tries: int = 6) -> list | None:
        for attempt in range(tries):
            req = urllib.request.Request(url, data=body, headers=headers,
                                         method="POST" if body else "GET")
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return json.loads(resp.read())
            except Exception as exc:  # noqa: BLE001 — backoff and retry
                wait = min(5.0 * (attempt + 1), 20.0)
                print(f"  attempt {attempt + 1}: {type(exc).__name__}: {exc} — retry in {wait:.0f}s")
                time.sleep(wait)
        return None

    batch_size = 100
    for start in range(0, len(corpus_ids), batch_size):
        batch = corpus_ids[start:start + batch_size]
        body = json.dumps({
            "ids": [f"CorpusId:{cid}" for cid in batch],
        }).encode()
        papers = fetch(
            "https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,abstract,year,externalIds",
            body,
        )
        if papers is None:
            # Fall back to single-item GETs so one bad id cannot sink the batch.
            papers = []
            for cid in batch:
                single = fetch(
                    f"https://api.semanticscholar.org/graph/v1/paper/CorpusId:{cid}?fields=abstract",
                    None,
                )
                papers.append(single)
                time.sleep(1.5)
        for cid, paper in zip(batch, papers or [None] * len(batch)):
            if isinstance(paper, dict):
                abstracts[cid] = paper.get("abstract")
            elif isinstance(paper, dict) or paper is None:
                abstracts[cid] = (paper or {}).get("abstract") if isinstance(paper, dict) else None
        time.sleep(3)

    # OpenAlex fallback: fetch abstracts for oa:W canonical ids that lack one
    # (S2 items carry "s2:" ids the run artifacts already cover when present).
    oa_ids = sorted({
        e["canonical_id"].removeprefix("oa:")
        for e in key
        if e["canonical_id"].startswith("oa:") or re.match(r"^W\d+$", e["canonical_id"])
    }) if not args.only_corpus else []
    for start in range(0, len(oa_ids), 10):
        batch = oa_ids[start:start + 10]
        pipe = "|".join(f"https://openalex.org/{wid}" for wid in batch)
        url = (
            "https://api.openalex.org/works?filter=ids.openalex:" + pipe
            + "&select=id,abstract_inverted_index&per-page=25&mailto=paperfinder"
        )
        payload = fetch(url, None, tries=3)
        results = (payload or {}).get("results") or []
        if not results:
            print(f"  oa batch {start}: no results")
        for work in results:
            wid = (work.get("id") or "").rsplit("/", 1)[-1]
            index = work.get("abstract_inverted_index")
            if wid and index:
                pairs = [(pos, word) for word, positions in index.items() for pos in positions]
                abstracts[wid] = " ".join(word for _, word in sorted(pairs))
        time.sleep(1)
    print(f"openalex ids requested: {len(oa_ids)}, abstracts total now: {sum(1 for v in abstracts.values() if v)}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(abstracts, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    have = sum(1 for v in abstracts.values() if v)
    print(json.dumps({"fetched": len(abstracts), "with_abstract": have}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
