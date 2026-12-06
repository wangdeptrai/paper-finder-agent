"""Validate the frozen development labels against the annotation contract (D7).

Checks, in order:
1. every record parses as AnnotationRecord (schema, polarity, evidence rules);
2. every judgment maps to a pair in the blinded input file with matching
   constraint kind and deterministic flag;
3. no duplicate independent judgments from one annotator for one pair;
4. every asserted non-deterministic state quotes an exact substring of the
   pair's abstract (or title when the abstract is null);
5. full-text depth is rejected when the pair has no full text;
6. coverage and label distribution are reported for the reliability manifest.

Writes artifacts/dev/label_validation_report.json and exits nonzero on any
schema or integrity failure.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from paperfinder.annotations import AnnotationRecord, DevPair, validate_annotation_records
from paperfinder.evidence import validate_locator

ROOT = Path(__file__).resolve().parents[1]
ANN = ROOT / "data" / "annotations"
ART = ROOT / "artifacts" / "dev"


def load_jsonl(path: Path) -> list[dict]:
    records = []
    for index, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if line:
            records.append(json.loads(line))
    return records


PAIR_FIELDS = {"query_id", "paper_id", "title", "abstract", "constraint", "fulltext_available", "source_hidden"}


def parse_pair(item: dict) -> DevPair:
    """Parse the enriched input record into the blinded DevPair schema."""

    return DevPair.model_validate({key: item[key] for key in PAIR_FIELDS if key in item})


def main() -> int:
    pairs_raw = load_jsonl(ANN / "dev_pairs_ai_input.jsonl")
    labels_raw = load_jsonl(ANN / "dev_pairs_ai_annotator_A.jsonl")
    unlabeled_raw = load_jsonl(ANN / "dev_pairs_unlabeled.jsonl")

    pairs: dict[tuple[str, str, str], DevPair] = {}
    for item in pairs_raw:
        pair = parse_pair(item)
        pairs[(pair.query_id, pair.paper_id, pair.constraint.id)] = pair
    unlabeled_keys = {
        (parse_pair(item).query_id, parse_pair(item).paper_id, parse_pair(item).constraint.id)
        for item in unlabeled_raw
    }

    problems: list[str] = []
    records: list[AnnotationRecord] = []
    for index, item in enumerate(labels_raw, 1):
        try:
            record = AnnotationRecord.model_validate(item)
        except Exception as exc:  # noqa: BLE001 - report, then fail at the end
            problems.append(f"record {index}: {exc}")
            continue
        records.append(record)

    # Cross-check against the blinded pair input.
    for record in records:
        key = (record.query_id, record.paper_id, record.constraint_id)
        pair = pairs.get(key)
        if pair is None:
            problems.append(f"{key}: no matching blinded pair")
            continue
        if record.constraint_kind != pair.constraint.kind:
            problems.append(f"{key}: constraint kind mismatch with pair")
        if record.deterministic != pair.constraint.deterministic:
            problems.append(f"{key}: deterministic flag mismatch with pair")
        if key not in unlabeled_keys:
            problems.append(f"{key}: not present in the frozen unlabeled set (blinding break?)")

    try:
        validate_annotation_records(records)
    except ValueError as exc:
        problems.append(str(exc))

    # Evidence quote must be an exact substring of the supplied source text.
    state_counter: Counter[str] = Counter()
    grade_counter: Counter[str] = Counter()
    asserted_states = {"supported", "contradicted", "violated", "explicitly_excluded"}
    locator_stats = {"valid": 0, "invalid": 0}
    for record in records:
        state_counter[record.state.value] += 1
        grade_counter[str(record.topical_grade)] += 1
        pair = pairs.get((record.query_id, record.paper_id, record.constraint_id))
        if record.state.value in asserted_states and record.evidence is not None and pair is not None:
            source = pair.abstract or pair.title
            validation = validate_locator(record.evidence, abstract=source)
            if validation.valid:
                locator_stats["valid"] += 1
            else:
                locator_stats["invalid"] += 1
                problems.append(
                    f"({record.query_id}, {record.paper_id}, {record.constraint_id}): "
                    f"quote invalid for asserted state {record.state.value}: {validation.reason}"
                )
        if (
            record.state.value in asserted_states
            and record.evidence is not None
            and record.evidence.source_depth == "full_text"
            and pair is not None
            and not pair.fulltext_available
        ):
            problems.append(
                f"({record.query_id}, {record.paper_id}, {record.constraint_id}): "
                "full-text evidence asserted but pair has no full text"
            )

    annotators = sorted({record.annotator_id for record in records})
    pair_keys = set(pairs)
    labeled_keys = {(r.query_id, r.paper_id, r.constraint_id) for r in records}
    missing = sorted(pair_keys - labeled_keys)
    extra = sorted(labeled_keys - pair_keys)

    report = {
        "pair_count": len(pairs),
        "annotation_count": len(records),
        "annotators": annotators,
        "missing_labels": len(missing),
        "unexpected_labels": len(extra),
        "state_distribution": dict(sorted(state_counter.items())),
        "topical_distribution": dict(sorted(grade_counter.items())),
        "locator_stats": locator_stats,
        "problems": problems,
    }
    ART.mkdir(parents=True, exist_ok=True)
    (ART / "label_validation_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
