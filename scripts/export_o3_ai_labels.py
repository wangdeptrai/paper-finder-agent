"""Draft labels for owner review; preserve provenance of inherited labels.

Run from the repository root: uv run python scripts/export_o3_ai_labels.py
Use --pool and --out for other blinded pools. The output is an AI draft,
not an independently human-annotated gold set.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from ai_annotate_pool import annotate_one
from canonicalize_pool import normalize_title

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "artifacts" / "v5" / "evaluation" / "pool_blinded.jsonl"
PRIOR = ROOT / "data" / "annotations" / "test_pool_labels.jsonl"
OUTPUT = ROOT / "artifacts" / "v5" / "evaluation" / "ai_labels_for_owner_review.jsonl"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def reuse_prior(item: dict, prior: dict | None) -> dict | None:
    if not prior or prior.get("query_id") != item["query_id"]:
        return None
    expected = {c["id"] for c in item["constraints"]}
    if {s["constraint_id"] for s in prior.get("states", [])} != expected:
        return None
    if len(item.get("year_candidates") or []) > 1 and any(
        c["kind"] == "metadata" and "year" in c["id"] for c in item["constraints"]
    ):
        return None
    # A prior draft is still a draft. Only labels that were previously
    # reviewed by the owner may carry that provenance into a rebuilt pool.
    prior_status = prior.get("review_status")
    status = (
        "owner_reviewed_prior_label"
        if prior_status == "owner_reviewed_prior_label" or prior_status is None
        else "needs_owner_review"
    )
    return {**prior, "review_status": status, "title": item["title"]}


def sanitize_draft(rows: list[dict], pool: list[dict]) -> int:
    by_id = {item["pair_id"]: item for item in pool}
    downgraded = 0
    for row in rows:
        if row.get("review_status") != "needs_owner_review":
            continue
        item = by_id[row["pair_id"]]
        kinds = {c["id"]: c["kind"] for c in item["constraints"]}
        for state in row["states"]:
            name = state["state"].upper()
            quote = state.get("quote") or ""
            if kinds[state["constraint_id"]] != "metadata" and name in {
                "SUPPORTED", "CONTRADICTED", "VIOLATED", "EXPLICITLY_EXCLUDED"
            } and (not quote or not any(quote in text for text in (
                item.get("title") or "", item.get("abstract") or ""
            ))):
                state["state"] = "UNKNOWN"
                state["rationale"] = "Model quote was not an exact source substring; review needed"
                state["quote"] = ""
                downgraded += 1
    return downgraded


async def main(
    pool_path: Path = POOL, prior_path: Path = PRIOR, output_path: Path = OUTPUT,
    *, resume: bool = False,
) -> int:
    sys.path.insert(0, str(ROOT / "src"))
    from paperfinder.config import Settings
    from paperfinder.llm_client import make_llm_client

    pool = load_jsonl(pool_path)
    prior_rows = load_jsonl(prior_path)
    old = {r["pair_id"]: r for r in prior_rows}
    old_by_title = {
        (row["query_id"], normalize_title(row["title"])): row
        for row in prior_rows if row.get("title")
    }
    client = make_llm_client(Settings.from_env())
    # The older annotation helper expects the gateway client's `.model` field.
    # OllamaClient exposes the model through settings instead.
    class AnnotationClient:
        model = getattr(client, "model", None) or client.settings.ollama_model

        async def generate_json(self, prompt):
            return await client.generate_json(prompt)

    annotation_client = AnnotationClient()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    partial_path = output_path.with_suffix(output_path.suffix + ".partial")
    previous = load_jsonl(partial_path) if resume and partial_path.is_file() else []
    by_id = {row["pair_id"]: row for row in previous}
    if len(by_id) != len(previous) or set(by_id) - {item["pair_id"] for item in pool}:
        raise ValueError("Partial export does not match the current pool")
    if not previous:
        partial_path.write_text("", encoding="utf-8")
    output = []
    for item in pool:
        if item["pair_id"] in by_id:
            output.append(by_id[item["pair_id"]])
            continue
        prior = old.get(item["pair_id"]) or old_by_title.get(
            (item["query_id"], normalize_title(item["title"]))
        )
        label = reuse_prior(item, prior)
        if label is not None:
            if prior["pair_id"] != item["pair_id"]:
                label["source_pair_id"] = prior["pair_id"]
            label["pair_id"] = item["pair_id"]
        else:
            label = await annotate_one(annotation_client, item)
            if label is None or {s["constraint_id"] for s in label["states"]} != {
                c["id"] for c in item["constraints"]
            }:
                label = {
                    "pair_id": item["pair_id"], "query_id": item["query_id"],
                    "annotator": "ai_unresolved", "topical_grade": 0,
                    "states": [
                        {"constraint_id": c["id"], "state": "UNKNOWN", "quote": "",
                         "rationale": "AI annotation failed; human review required"}
                        for c in item["constraints"]
                    ],
                    "degraded": True,
                }
            label["review_status"] = "needs_owner_review"
            label["title"] = item["title"]
        output.append(label)
        with partial_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(label, ensure_ascii=False) + "\n")
        if len(output) % 10 == 0:
            print(f"progress={len(output)}/{len(pool)}", flush=True)

    if len(output) != len(pool) or len({r["pair_id"] for r in output}) != len(pool):
        raise ValueError("AI export does not cover the pool exactly once")
    downgraded = sanitize_draft(output, pool)
    output_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in output),
        encoding="utf-8",
    )
    partial_path.unlink()
    inherited = sum(bool(row.get("source_pair_id")) or row["pair_id"] in old for row in output)
    failed = sum(bool(row.get("degraded")) for row in output)
    generated = len(output) - inherited - failed
    print(json.dumps({"output": str(output_path), "rows": len(output), "inherited": inherited,
                      "generated": generated, "failed": failed,
                      "invalid_quotes_downgraded": downgraded}))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, default=POOL)
    parser.add_argument("--prior", type=Path, default=PRIOR)
    parser.add_argument("--out", type=Path, default=OUTPUT)
    parser.add_argument("--sanitize-existing", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.sanitize_existing:
        pool_rows = load_jsonl(args.pool)
        label_rows = load_jsonl(args.out)
        changed = sanitize_draft(label_rows, pool_rows)
        args.out.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in label_rows),
            encoding="utf-8",
        )
        print(json.dumps({"rows": len(label_rows), "invalid_quotes_downgraded": changed}))
    else:
        raise SystemExit(asyncio.run(main(args.pool, args.prior, args.out, resume=args.resume)))
