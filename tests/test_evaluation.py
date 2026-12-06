"""Hand-checked fixtures for pooling and metric code."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import analyze_evaluation as analysis
import canonicalize_pool as pooling

QUERY = "test-neg-01"


def record(arm: str, titles_ids: list[tuple[str, str]], flagged: list[str] | None = None) -> dict:
    return {
        "query_id": QUERY,
        "arm": arm,
        "flagged_titles": [pooling.normalize_title(t) for t in flagged or []],
        "top10": [
            {"rank": rank, "title": title, "url_or_id": url}
            for rank, (title, url) in enumerate(titles_ids, start=1)
        ],
    }


def build(records: list[dict]):
    blinded, key, report = pooling.build_pool(records, {}, seed=1)
    return blinded, key, report


def labels_for(blinded: list[dict], grades: dict[str, tuple[int, str]]) -> dict:
    return {
        row["pair_id"]: {
            "pair_id": row["pair_id"],
            "topical_grade": grades[row["title"].lower()][0],
            "states": [{"constraint_id": "exclude_x", "state": grades[row["title"].lower()][1]}],
        }
        for row in blinded
        if row["title"].lower() in grades
    }


def test_same_title_under_different_ids_keeps_every_arm_rank() -> None:
    blinded, key, _ = build(
        [
            record("agent_refine", [("Paper One", "https://openalex.org/W1")]),
            record("asta", [("Paper one.", "https://api.semanticscholar.org/CorpusId:9")]),
        ]
    )
    assert len(blinded) == 1
    assert key[0]["best_rank_per_arm"] == {"agent_refine": 1, "asta": 1}


def test_primary_pool_excludes_keyword_sensitivity_arm() -> None:
    external = [
        record("asta", [("A", "https://example.org/a")]),
        record("scholar_B_keyword", [("B", "https://example.org/b")]),
    ]
    primary = pooling.select_external_records(external, include_keyword=False)
    sensitivity = pooling.select_external_records(external, include_keyword=True)
    assert len(build(primary)[0]) == 1
    assert len(build(sensitivity)[0]) == 2


def test_conflicting_years_require_adjudication() -> None:
    first = record("asta", [("Same Paper", "https://example.org/a")])
    second = record("scholar_A_natural", [("Same Paper", "https://example.org/b")])
    first["top10"][0]["year"] = 2023
    second["top10"][0]["year"] = 2025
    blinded, _, report = build([first, second])
    assert blinded[0]["year"] is None
    assert blinded[0]["year_candidates"] == [2023, 2025]
    assert report["queries"][QUERY]["year_conflicts"] == 1


def test_metrics_accept_legacy_lowercase_label_states() -> None:
    assert analysis._violated({"states": [{"constraint_id": "exclude_x", "state": "violated"}]})
    assert analysis._useful({
        "topical_grade": 3,
        "states": [{"constraint_id": "topic_x", "state": "supported"}],
    })


def test_duplicate_inside_one_list_earns_no_second_credit() -> None:
    blinded, key, report = build(
        [
            record(
                "agent_refine",
                [("A", "https://openalex.org/W1"), ("A", "https://openalex.org/W2")],
            )
        ]
    )
    metrics = analysis.external_metrics(
        analysis.arm_rankings(key), key, labels_for(blinded, {"a": (3, "UNKNOWN")})
    )
    cell = metrics["per_query"][QUERY]["agent_refine"]
    assert report["queries"][QUERY]["duplicates_within_arm"] == 1
    assert cell["P@5"] == 0.2 and cell["nDCG@10"] == 1.0


def test_unjudged_items_give_bounds_instead_of_a_point_value() -> None:
    blinded, key, _ = build(
        [record("asta", [("A", "https://openalex.org/W1"), ("B", "https://openalex.org/W2")])]
    )
    metrics = analysis.external_metrics(
        analysis.arm_rankings(key), key, labels_for(blinded, {"a": (2, "UNKNOWN")})
    )
    cell = metrics["per_query"][QUERY]["asta"]
    assert "nDCG@10" not in cell
    assert cell["P@5_bounds"] == [0.2, 0.4]


def test_violation_recall_counts_flags_not_mere_absence_from_top_five() -> None:
    good = ("Good", "https://openalex.org/W1")
    bad = ("Bad", "https://openalex.org/W2")
    blinded, key, _ = build(
        [
            # Flags the violating paper and keeps it out of the list.
            record("agent_refine", [good], flagged=["Bad"]),
            # Never surfaces or flags it.
            record("agent_baseline_abs", [good]),
            # Returns it as acceptable.
            record("asta", [bad, good]),
        ]
    )
    labels = labels_for(blinded, {"good": (3, "UNKNOWN"), "bad": (2, "VIOLATED")})
    result = analysis.o3_metrics(analysis.arm_rankings(key), key, labels)
    arms = result["per_query"][QUERY]["arms"]
    assert arms["agent_refine"]["ViolationRecall"] == 1.0
    assert arms["agent_baseline_abs"]["ViolationRecall"] == 0.0
    assert arms["asta"]["ViolationRecall"] is None
    assert arms["asta"]["FalseAccept@5"] == 0.5
    assert arms["asta"]["ExclusionUnknown@5"] == 0.2


def test_exact_sign_flip_matches_hand_calculation() -> None:
    # All eight assignments of three equal differences: only two are as extreme.
    assert analysis.sign_flip_p([1.0, 1.0, 1.0]) == 0.25
