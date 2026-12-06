"""Correct direct-match grades on the three frozen navigational queries."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from canonicalize_pool import normalize_title

TARGET_PREFIXES = {
    "test-nav-01": ("pasa an llm agent for comprehensive academic paper search",),
    "test-nav-02": ("table as search ",),
    "test-nav-03": ("fire fact checking with iterative retrieval and verification",),
}


def is_target(query_id: str, title: str) -> bool:
    normalized = normalize_title(title)
    return any(normalized.startswith(prefix.strip()) for prefix in TARGET_PREFIXES.get(query_id, ()))


def correct_navigation(row: dict) -> tuple[dict, list[dict]]:
    if row["query_id"] not in TARGET_PREFIXES:
        return row, []
    item = json.loads(json.dumps(row))
    changes = []
    target = is_target(item["query_id"], item["title"])
    grade = item["topical_grade"]
    desired_grade = 3 if target else min(grade, 2)
    if grade != desired_grade:
        changes.append({"field": "topical_grade", "old": grade, "new": desired_grade})
        item["topical_grade"] = desired_grade
    state = next(s for s in item["states"] if s["constraint_id"].startswith("target_"))
    current = state["state"].upper()
    if target and current != "SUPPORTED":
        changes.append({"field": state["constraint_id"], "old": current, "new": "SUPPORTED"})
        state.update(state="SUPPORTED", quote=item["title"], source_locator="title",
                     rationale="Title identifies the requested work")
    elif not target and current == "SUPPORTED":
        changes.append({"field": state["constraint_id"], "old": current, "new": "UNKNOWN"})
        state.update(state="UNKNOWN", quote="", rationale="Related paper is not the requested work")
        state.pop("source_locator", None)
    if changes:
        item["review_status"] = "needs_owner_review"
        item.setdefault("audit_flags", []).append("navigational_target_correction")
    return item, changes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    rows = [json.loads(line) for line in args.labels.read_text(encoding="utf-8").splitlines() if line]
    corrected = []
    log = []
    for row in rows:
        item, changes = correct_navigation(row)
        corrected.append(item)
        if changes:
            log.append({"pair_id": row["pair_id"], "query_id": row["query_id"],
                        "title": row["title"], "changes": changes})
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in corrected), encoding="utf-8")
    args.log.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"rows": len(corrected), "changed_pairs": len(log),
                      "changed_fields": sum(len(entry["changes"]) for entry in log)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
