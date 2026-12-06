"""Check an AI label draft against the blinded pool and conservatively correct it.

This is a mechanical evidence audit, not independent human adjudication.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ASSERTED = {"SUPPORTED", "CONTRADICTED", "VIOLATED", "EXPLICITLY_EXCLUDED"}
POSITIVE = {"SUPPORTED", "CONTRADICTED", "UNKNOWN", "UNREADABLE"}
EXCLUSION = {"VIOLATED", "EXPLICITLY_EXCLUDED", "NO_VIOLATION_FOUND", "UNKNOWN", "UNREADABLE"}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def expected_year_state(item: dict, constraint_id: str) -> str:
    years = item.get("year_candidates") or ([item["year"]] if item.get("year") else [])
    if not years:
        return "UNKNOWN"
    if constraint_id.endswith("_on"):
        cutoff = int(constraint_id.split("_")[1])
        decisions = {year >= cutoff for year in years}
    else:
        target = int(constraint_id.split("_")[1])
        decisions = {year == target for year in years}
    return "UNKNOWN" if len(decisions) > 1 else "SUPPORTED" if True in decisions else "CONTRADICTED"


def expected_venue_state(item: dict, constraint_id: str) -> str:
    venue = (item.get("venue") or "").lower()
    if not venue:
        return "UNKNOWN"
    aliases = {
        "venue_neurips": ("neurips", "neural information processing systems"),
        "venue_emnlp": ("emnlp", "empirical methods in natural language processing"),
    }
    # A nonmatching venue field is often only the preprint or one version of
    # a paper; it is insufficient to refute a publication-venue requirement.
    return "SUPPORTED" if any(alias in venue for alias in aliases[constraint_id]) else "UNKNOWN"


def audit(pool: list[dict], labels: list[dict]) -> tuple[list[dict], dict]:
    by_id = {item["pair_id"]: item for item in pool}
    if len(by_id) != len(pool):
        raise ValueError("duplicate pair IDs in pool")
    if len(labels) != len(pool) or {row["pair_id"] for row in labels} != set(by_id):
        raise ValueError("labels must cover the pool exactly")
    if len({row["pair_id"] for row in labels}) != len(labels):
        raise ValueError("duplicate pair IDs in labels")

    output: list[dict] = []
    flags: list[dict] = []
    changes = Counter()
    for original in labels:
        row = json.loads(json.dumps(original))
        item = by_id[row["pair_id"]]
        if row["query_id"] != item["query_id"]:
            raise ValueError(f"query ID mismatch: {row['pair_id']}")
        constraints = {c["id"]: c for c in item["constraints"]}
        states = row.get("states") or []
        if len(states) != len(constraints) or {s["constraint_id"] for s in states} != set(constraints):
            raise ValueError(f"constraint coverage mismatch: {row['pair_id']}")
        if row.get("topical_grade") not in (0, 1, 2, 3):
            raise ValueError(f"invalid topical grade: {row['pair_id']}")
        item_flags = []
        if not item.get("abstract"):
            item_flags.append("abstract_unavailable")
        if row.get("degraded"):
            item_flags.append("model_unresolved")
        if len(item.get("year_candidates") or []) > 1:
            item_flags.append("year_conflict")
        for state in states:
            constraint = constraints[state["constraint_id"]]
            value = str(state["state"]).upper()
            allowed = EXCLUSION if constraint["kind"] == "exclusion" else POSITIVE
            if value not in allowed:
                state.update(state="UNKNOWN", quote="", rationale=f"Invalid {constraint['kind']} state {value} in AI draft")
                item_flags.append("invalid_state_downgraded")
                changes["invalid_state_downgraded"] += 1
                value = "UNKNOWN"
            state["state"] = value
            quote = state.get("quote") or ""
            if constraint["kind"] != "metadata" and value in ASSERTED and (
                not quote or not any(quote in text for text in (item.get("title") or "", item.get("abstract") or ""))
            ):
                state.update(state="UNKNOWN", quote="", rationale="Asserted state lacks an exact title/abstract quote")
                state.pop("source_locator", None)
                item_flags.append("unsupported_assertion_downgraded")
                changes["unsupported_assertion_downgraded"] += 1
            elif constraint["kind"] != "metadata" and value in ASSERTED:
                state["source_locator"] = "abstract" if quote in (item.get("abstract") or "") else "title"
            if constraint["kind"] == "exclusion" and value == "NO_VIOLATION_FOUND":
                # The draft used only title/abstract evidence, which cannot
                # establish that the method was inspected for an absence.
                state.update(state="UNKNOWN", quote="", rationale="No full-text inspection recorded for exclusion")
                state.pop("source_locator", None)
                item_flags.append("uninspected_exclusion_downgraded")
                changes["uninspected_exclusion_downgraded"] += 1
            if constraint["kind"] == "metadata" and state["constraint_id"].startswith("year_"):
                state["source_locator"] = "year_candidates"
                expected = expected_year_state(item, state["constraint_id"])
                if value != expected:
                    state.update(state=expected, quote="", rationale="Checked against year candidates in blinded pool")
                    item_flags.append("year_state_corrected")
                    changes["year_state_corrected"] += 1
            if constraint["kind"] == "metadata" and state["constraint_id"].startswith("venue_"):
                state["source_locator"] = "venue"
                expected = expected_venue_state(item, state["constraint_id"])
                if value != expected:
                    state.update(state=expected, quote="", rationale="Checked against venue in blinded pool")
                    item_flags.append("venue_state_corrected")
                    changes["venue_state_corrected"] += 1
        if any(flag.endswith(("downgraded", "corrected")) for flag in item_flags):
            row["review_status"] = "needs_owner_review"
        if item_flags:
            row["audit_flags"] = sorted(set(item_flags))
            flags.append({
                "pair_id": row["pair_id"], "query_id": row["query_id"],
                "title": item["title"], "flags": row["audit_flags"],
            })
        output.append(row)
    report = {
        "pairs": len(output),
        "abstracts_present": sum(bool(item.get("abstract")) for item in pool),
        "review_status": dict(Counter(row.get("review_status") for row in output)),
        "flag_counts": dict(Counter(flag for row in flags for flag in row["flags"])),
        "corrections": dict(changes),
        "flagged_items": flags,
        "scope": "Mechanical evidence audit of AI draft; owner adjudication still required",
    }
    return output, report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    output, report = audit(load_jsonl(args.pool), load_jsonl(args.labels))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in output), encoding="utf-8")
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "flagged_items"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
