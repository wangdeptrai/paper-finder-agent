"""Evidence checks for the full blinded pool's AI draft."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from audit_full_pool_labels import audit, expected_venue_state


def test_audit_downgrades_unsupported_exclusion_and_resolves_year() -> None:
    pool = [{
        "pair_id": "p1", "query_id": "q1", "title": "A study", "abstract": "We use graphs.",
        "year": None, "year_candidates": [2022, 2024],
        "constraints": [
            {"id": "year_2023_on", "kind": "metadata"},
            {"id": "topic_graph", "kind": "positive"},
            {"id": "exclude_labels", "kind": "exclusion"},
        ],
    }]
    labels = [{
        "pair_id": "p1", "query_id": "q1", "topical_grade": 2,
        "review_status": "owner_reviewed_prior_label",
        "states": [
            {"constraint_id": "year_2023_on", "state": "SUPPORTED", "quote": ""},
            {"constraint_id": "topic_graph", "state": "SUPPORTED", "quote": "invented quote"},
            {"constraint_id": "exclude_labels", "state": "NO_VIOLATION_FOUND", "quote": ""},
        ],
    }]
    result, report = audit(pool, labels)
    assert [s["state"] for s in result[0]["states"]] == ["UNKNOWN", "UNKNOWN", "UNKNOWN"]
    assert result[0]["review_status"] == "needs_owner_review"
    assert report["corrections"] == {
        "year_state_corrected": 1,
        "unsupported_assertion_downgraded": 1,
        "uninspected_exclusion_downgraded": 1,
    }


def test_venue_aliases_require_metadata() -> None:
    assert expected_venue_state({"venue": "Advances in Neural Information Processing Systems"}, "venue_neurips") == "SUPPORTED"
    assert expected_venue_state({"venue": "ACL"}, "venue_emnlp") == "UNKNOWN"
    assert expected_venue_state({"venue": ""}, "venue_emnlp") == "UNKNOWN"


def test_wrong_state_vocabulary_becomes_unknown() -> None:
    pool = [{
        "pair_id": "p2", "query_id": "q2", "title": "A study", "abstract": "Text.",
        "constraints": [{"id": "topic", "kind": "positive"}],
    }]
    labels = [{
        "pair_id": "p2", "query_id": "q2", "topical_grade": 1,
        "states": [{"constraint_id": "topic", "state": "VIOLATED", "quote": "Text."}],
    }]
    result, report = audit(pool, labels)
    assert result[0]["states"][0]["state"] == "UNKNOWN"
    assert report["corrections"]["invalid_state_downgraded"] == 1
