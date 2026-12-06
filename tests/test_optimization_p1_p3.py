"""Tests for the deterministic optimization levers (research brief P1-P3)."""

from __future__ import annotations

from paperfinder.query_plan import (
    paper_title_is_survey,
    parse_query,
    retrieval_sub_queries,
    survey_exclusion_constraints,
)
from paperfinder.ranking import apply_retrieval_priors, fuse_ranks
from paperfinder.schemas import EvidenceState, Paper
from paperfinder.verification import apply_metadata_certificates


def test_retrieval_sub_queries_strip_exclusion_and_year() -> None:
    plan = parse_query(
        "Papers since 2023 on retrieving scientific papers for literature "
        "reviews, excluding methods that require relevance judgments"
    )
    subs = retrieval_sub_queries(plan)
    assert len(subs) == 2
    assert "excluding" not in subs[0].lower()
    assert "2023" not in subs[0]
    assert "relevance judgments" not in subs[0].lower()


def test_survey_exclusion_constraints_detects_survey_predicates() -> None:
    survey_plan = parse_query(
        "RAG for scientific question answering since 2023, excluding surveys and position papers"
    )
    assert [c.id for c in survey_exclusion_constraints(survey_plan)] == ["exclude_1"]
    tool_plan = parse_query(
        "Test-time scaling methods for reasoning that do not use external tools"
    )
    assert survey_exclusion_constraints(tool_plan) == []


def test_paper_title_is_survey_lexicon() -> None:
    assert paper_title_is_survey("A Survey of RAG Methodologies")
    assert paper_title_is_survey("X: A Systematic Review of Y")
    assert not paper_title_is_survey("Surveying the mountain terrain with drones")


def test_doctype_certificate_marks_survey_violated() -> None:
    plan = parse_query(
        "RAG for scientific question answering since 2023, excluding surveys and position papers"
    )
    papers = [
        Paper(canonical_id="oa:W1", title="A Survey of RAG", year=2024, doctype="review"),
        Paper(canonical_id="oa:W2", title="A Primary RAG Method", year=2024, doctype="article"),
    ]
    apply_metadata_certificates(plan, papers)
    survey = next(p for p in papers if p.title == "A Survey of RAG")
    primary = next(p for p in papers if p.title == "A Primary RAG Method")
    survey_state = next(
        c for c in survey.certificates if c.constraint_id == "exclude_1"
    )
    primary_state = next(
        c for c in primary.certificates if c.constraint_id == "exclude_1"
    )
    assert survey_state.state == EvidenceState.VIOLATED
    assert survey_state.rationale.startswith("deterministic doctype check")
    # Absence of a survey marker is never asserted as satisfaction.
    assert primary_state.state == EvidenceState.UNKNOWN


def test_retrieval_priors_are_bounded_and_reorder() -> None:
    query = "detecting hallucinations in large language model outputs"
    on_topic = Paper(canonical_id="oa:W1", title="Detecting hallucinations in LLMs",
                     citation_count=5000)
    off_topic = Paper(canonical_id="oa:W2", title="Dental biomaterials history",
                      citation_count=900)
    fused = fuse_ranks([[off_topic], [on_topic]])
    ordered = apply_retrieval_priors(fused, query)
    assert ordered[0].canonical_id == "oa:W1"
    # Priors stay small relative to a single RRF list entry (1/61 ~ 0.016).
    assert all(p.rrf_score < 0.06 for p in ordered)


def test_survey_penalty_downgrades_domain_reviews_but_not_survey_queries() -> None:
    method_query = "retrieving scientific papers for literature reviews"
    on_topic_tool = Paper(
        canonical_id="oa:W1", title="LitLLM: a toolkit for scientific review",
        source_ranks={"openalex": 2},
    )
    domain_review = Paper(
        canonical_id="oa:W2",
        title="Occurrence of mycotoxins in food: a systematic literature review",
        doctype="review",
        source_ranks={"openalex": 1},
    )
    fused = fuse_ranks([[domain_review], [on_topic_tool]])
    ordered = apply_retrieval_priors(fused, method_query)
    assert ordered[0].canonical_id == "oa:W1"

    survey_query = "find survey papers on hallucination detection"
    fused2 = fuse_ranks([[domain_review.model_copy(deep=True)], [on_topic_tool.model_copy(deep=True)]])
    ordered2 = apply_retrieval_priors(fused2, survey_query)
    # The penalty is disabled when the query itself asks for surveys, so the
    # domain review keeps its RRF lead.
    assert ordered2[0].canonical_id == "oa:W2"
