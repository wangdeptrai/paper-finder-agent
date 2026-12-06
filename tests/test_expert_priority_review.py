"""Narrow regression cases for the evidence-backed expert review pass."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from expert_priority_review import apply_decision


def test_survey_exclusion_uses_exact_title_evidence() -> None:
    item = {"title": "A survey on retrieval", "abstract": "", "constraints": [
        {"id": "exclude_surveys", "kind": "exclusion"},
    ]}
    label = {"pair_id": "p", "query_id": "q", "topical_grade": 2, "states": [
        {"constraint_id": "exclude_surveys", "state": "UNKNOWN", "quote": ""},
    ]}
    decision = {"states": {"exclude_surveys": {
        "state": "VIOLATED", "quote": "survey", "rationale": "Explicit survey title",
    }}}
    corrected, changes = apply_decision(item, label, decision)
    assert corrected["states"][0]["state"] == "VIOLATED"
    assert corrected["states"][0]["source_locator"] == "title"
    assert changes[0]["old"] == "UNKNOWN"


def test_unverifiable_state_is_rejected() -> None:
    item = {"title": "Paper", "abstract": "No evidence.", "constraints": [
        {"id": "topic_x", "kind": "positive"},
    ]}
    label = {"pair_id": "p", "query_id": "q", "topical_grade": 2, "states": [
        {"constraint_id": "topic_x", "state": "UNKNOWN", "quote": ""},
    ]}
    decision = {"states": {"topic_x": {
        "state": "SUPPORTED", "quote": "missing quote", "rationale": "bad",
    }}}
    try:
        apply_decision(item, label, decision)
    except ValueError as exc:
        assert "not an exact" in str(exc)
    else:
        raise AssertionError("unsupported expert decision was accepted")
