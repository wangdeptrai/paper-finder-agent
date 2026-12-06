"""Break a reliability-benchmark run down by constraint group (post-hoc analysis).

Reads one ``responses.jsonl`` and separates what the model answered from what
survived evidence validation. It does not change the frozen gate thresholds or
the gate decision; it explains them.

  python scripts/analyze_benchmark.py artifacts/dev/benchmark/<run-name>
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ASSERTED = {"supported", "contradicted", "violated", "explicitly_excluded"}


def raw_state(row: dict) -> str | None:
    try:
        return json.loads(row["raw_text"])["decisions"][0]["state"]
    except (TypeError, KeyError, IndexError, json.JSONDecodeError):
        return None


def analyze(rows: list[dict]) -> dict:
    groups: dict[str, Counter] = {}
    for row in rows:
        group = "metadata" if row.get("deterministic") else row["constraint_kind"]
        counts = groups.setdefault(group, Counter())
        counts["pairs"] += 1
        parsed = row.get("parsed")
        if not parsed:
            counts["unparsed"] += 1
            continue
        raw, final = raw_state(row), parsed["decisions"][0]["state"]
        counts["raw_correct"] += raw == row.get("human_state")
        counts["validated_correct"] += final == row.get("human_state")
        counts["raw_asserted"] += raw in ASSERTED
        counts["asserted_with_valid_evidence"] += raw in ASSERTED and final == raw
    semantic = Counter()
    for name, counts in groups.items():
        if name != "metadata":
            semantic.update(counts)
    total = len(rows)
    metadata_pairs = groups.get("metadata", Counter())["pairs"]
    return {
        "pairs": total,
        "groups": {name: dict(counts) for name, counts in sorted(groups.items())},
        "semantic_only": dict(semantic),
        "semantic_raw_accuracy": (
            round(semantic["raw_correct"] / semantic["pairs"], 3) if semantic["pairs"] else None
        ),
        "semantic_validated_accuracy": (
            round(semantic["validated_correct"] / semantic["pairs"], 3)
            if semantic["pairs"]
            else None
        ),
        # The honest locator metric: measured on what the model asserted, before
        # invalid quotes are downgraded.
        "semantic_raw_locator_validity": (
            round(semantic["asserted_with_valid_evidence"] / semantic["raw_asserted"], 3)
            if semantic["raw_asserted"]
            else None
        ),
        "accuracy_ceiling_without_metadata_in_prompt": (
            round((total - metadata_pairs) / total, 3) if total else None
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-hoc benchmark breakdown")
    parser.add_argument("run_dir", type=Path)
    args = parser.parse_args()
    path = args.run_dir / "responses.jsonl"
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    result = analyze(rows)
    (args.run_dir / "breakdown.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
