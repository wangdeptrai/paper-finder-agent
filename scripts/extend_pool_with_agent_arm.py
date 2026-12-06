"""Carry existing AI-draft labels onto a rebuilt pool and label only the new pairs.

The 440-pair pool had agent results for the 8 O3 queries only. Rebuilding it with
agent runs for all 20 queries gives some papers a new identity (the agent id wins
over the Asta id), so their pair ids change. This script

  1. maps every old label to the new pair id by (query id, normalized title),
  2. labels the pairs that are new with the local model, using the same prompt,
  3. applies the same mechanical evidence audit to those new labels.

Nothing here is a human label. New rows carry ``needs_owner_review``.

  python scripts/extend_pool_with_agent_arm.py --new-pool <pool_blinded.jsonl> \
      --old-ready <pool_blinded_ready.jsonl> --old-labels <labels.jsonl> --out <dir>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ai_annotate_pool import annotate_one  # noqa: E402
from audit_full_pool_labels import audit  # noqa: E402

from paperfinder.config import Settings  # noqa: E402
from paperfinder.llm_client import make_llm_client  # noqa: E402


def load_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def norm(title: str) -> str:
    text = unicodedata.normalize("NFKD", title or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text)).strip()


def key(row: dict) -> tuple[str, str]:
    return row["query_id"], norm(row["title"])


def merge_pool(new_pool: list[dict], old_ready: list[dict]) -> tuple[list[dict], set[str]]:
    """Ready rows for the new pool; returns them and the new pair ids lacking old labels."""

    old_by_key = {key(row): row for row in old_ready}
    ready, fresh = [], set()
    for row in new_pool:
        old = old_by_key.get(key(row))
        if old is None:
            merged = dict(row)
            merged["year_candidates"] = [row["year"]] if row.get("year") else []
            fresh.add(row["pair_id"])
        else:
            # Keep the enrichment (abstract, year candidates) done for the old pool.
            merged = dict(old)
            merged["pair_id"] = row["pair_id"]
            merged["blind_position"] = row["blind_position"]
        ready.append(merged)
    return ready, fresh


def carry_labels(old_labels: list[dict], old_ready: list[dict], ready: list[dict]) -> list[dict]:
    old_key = {row["pair_id"]: key(row) for row in old_ready}
    new_id = {key(row): row["pair_id"] for row in ready}
    carried = []
    for label in old_labels:
        target = new_id.get(old_key.get(label["pair_id"], ("", "")))
        if target is None:
            continue
        copy = json.loads(json.dumps(label))
        copy["pair_id"] = target
        copy["carried_from_pair_id"] = label["pair_id"]
        carried.append(copy)
    return carried


async def label_new(items: list[dict]) -> tuple[list[dict], int]:
    settings = Settings.from_env()
    client = make_llm_client(settings)
    if not hasattr(client, "model"):  # annotate_one names the annotator after it
        client.model = settings.ollama_model
    labels, retried = [], 0
    for index, item in enumerate(items, start=1):
        label = await annotate_one(client, item)
        if label is None:  # one retry, as the earlier pass did for unparseable answers
            retried += 1
            label = await annotate_one(client, item)
        if label is None:
            label = {
                "pair_id": item["pair_id"],
                "query_id": item["query_id"],
                "annotator": "local_degraded_fallback",
                "pass_no": 1,
                "topical_grade": 0,
                "degraded": True,
                "states": [
                    {
                        "constraint_id": c["id"],
                        "state": "unknown",
                        "quote": "",
                        "source": "ai_pass",
                        "rationale": "annotator call failed; unknown by policy",
                    }
                    for c in item["constraints"]
                ],
            }
        label["title"] = item["title"]
        label["review_status"] = "needs_owner_review"
        labels.append(label)
        if index % 10 == 0:
            print(json.dumps({"labeled": index, "of": len(items)}), flush=True)
    return labels, retried


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-pool", type=Path, required=True)
    parser.add_argument("--old-ready", type=Path, required=True)
    parser.add_argument("--old-labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    new_pool = load_jsonl(args.new_pool)
    old_ready = load_jsonl(args.old_ready)
    ready, fresh = merge_pool(new_pool, old_ready)
    carried = carry_labels(load_jsonl(args.old_labels), old_ready, ready)
    covered = {row["pair_id"] for row in carried}
    todo = [row for row in ready if row["pair_id"] not in covered]
    if {row["pair_id"] for row in todo} != fresh:
        raise SystemExit("unexpected: pairs without a carried label differ from new pairs")
    print(json.dumps({"pool": len(ready), "carried": len(carried), "to_label": len(todo)}))

    new_labels, retried = await label_new(todo)
    audited, report = audit(todo, new_labels)
    labels = carried + audited
    if {row["pair_id"] for row in labels} != {row["pair_id"] for row in ready}:
        raise SystemExit("labels do not cover the pool exactly")

    args.out.mkdir(parents=True, exist_ok=True)
    write = lambda name, rows: (args.out / name).write_text(  # noqa: E731
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
    )
    write("pool_blinded_ready.jsonl", ready)
    write("ai_labels_extended.jsonl", labels)
    summary = {
        "pool_pairs": len(ready),
        "labels_carried_from_old_pool": len(carried),
        "labels_new_local_model": len(audited),
        "unparseable_first_attempt": retried,
        "degraded_after_retry": sum(bool(r.get("degraded")) for r in audited),
        "audit_corrections_on_new": report["corrections"],
        "review_status": dict(Counter(r.get("review_status") for r in labels)),
        "scope": "AI draft; the new rows are local-model labels awaiting owner review",
    }
    (args.out / "extension_report.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
