"""Navigational relevance must identify the requested work, not its topic."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from audit_navigational_labels import correct_navigation, is_target


def test_target_titles_and_related_papers() -> None:
    assert is_target("test-nav-01", "PaSa: An LLM Agent for Comprehensive Academic Paper Search")
    assert is_target("test-nav-02", "Table-as-Search: Agentic Information Seeking is Table Completion")
    assert is_target("test-nav-03", "FIRE: Fact-checking with Iterative Retrieval and Verification")
    assert not is_target("test-nav-03", "R3Check: Iterative Retrieval for Fact Checking")


def test_related_paper_loses_direct_match_and_target_state() -> None:
    row = {
        "pair_id": "p", "query_id": "test-nav-01", "title": "SPAR: Academic Paper Search",
        "topical_grade": 3, "states": [{
            "constraint_id": "target_pasa", "state": "SUPPORTED", "quote": "Academic Paper Search",
        }],
    }
    corrected, changes = correct_navigation(row)
    assert corrected["topical_grade"] == 2
    assert corrected["states"][0]["state"] == "UNKNOWN"
    assert len(changes) == 2
