"""Fill missing pool abstracts using exact-title OpenAlex matches with raw traces."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import unicodedata
from pathlib import Path

import httpx


def normalize_title(title: str) -> str:
    text = unicodedata.normalize("NFKD", title).lower()
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def exact_abstract(title: str, results: list[dict]) -> tuple[str, str] | None:
    matches = []
    for work in results:
        if normalize_title(work.get("title") or "") != normalize_title(title):
            continue
        index = work.get("abstract_inverted_index") or {}
        pairs = sorted((pos, word) for word, positions in index.items() for pos in positions)
        if pairs:
            matches.append((" ".join(word for _, word in pairs), work.get("id") or ""))
    # Two different abstracts under the same title need manual version resolution.
    return matches[0] if len({abstract for abstract, _ in matches}) == 1 else None


async def fetch_one(client: httpx.AsyncClient, row: dict, raw_dir: Path) -> tuple[str, str, str] | None:
    params = {
        "search": row["title"],
        "per-page": 5,
        "select": "id,title,abstract_inverted_index,publication_year",
    }
    for attempt in range(3):
        try:
            response = await client.get("https://api.openalex.org/works", params=params)
            raw_dir.joinpath(f"{row['pair_id']}.json").write_text(
                json.dumps({"status": response.status_code, "url": str(response.url),
                            "body": response.json()}, ensure_ascii=False), encoding="utf-8"
            )
            if response.status_code in {429, 500, 502, 503, 504}:
                await asyncio.sleep(2 ** attempt)
                continue
            response.raise_for_status()
            match = exact_abstract(row["title"], response.json().get("results") or [])
            return (row["pair_id"], *match) if match else None
        except (httpx.HTTPError, ValueError):
            await asyncio.sleep(2 ** attempt)
    return None


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    args = parser.parse_args()
    if args.out.resolve() == args.pool.resolve():
        parser.error("--out must differ from --pool")
    rows = [json.loads(line) for line in args.pool.read_text(encoding="utf-8").splitlines() if line]
    missing = [row for row in rows if not row.get("abstract") and row.get("title")]
    args.raw_dir.mkdir(parents=True, exist_ok=True)
    async with httpx.AsyncClient(timeout=30, verify=True, trust_env=True) as client:
        semaphore = asyncio.Semaphore(3)

        async def bounded(row: dict):
            async with semaphore:
                return await fetch_one(client, row, args.raw_dir)

        fetched = await asyncio.gather(*(bounded(row) for row in missing))
    matches = {pair_id: (abstract, source) for result in fetched if result for pair_id, abstract, source in [result]}
    provenance = []
    for row in rows:
        found = matches.get(row["pair_id"])
        if found and not row.get("abstract"):
            row["abstract"] = found[0]
            provenance.append({"pair_id": row["pair_id"], "openalex_id": found[1]})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.provenance.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8"
    )
    args.provenance.write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(rows), "missing_before": len(missing),
                      "filled": len(provenance), "missing_after": sum(not x.get("abstract") for x in rows)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
