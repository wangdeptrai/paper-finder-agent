import pytest
from pydantic import ValidationError

from paperfinder.annotations import (
    AnnotationRecord,
    DevConstraint,
    DevQuery,
    QueryCategory,
    ReliabilityManifest,
    TopicalGrade,
    validate_annotation_records,
)
from paperfinder.schemas import ConstraintKind, EvidenceLocator, EvidenceState


def _exclusion() -> DevConstraint:
    return DevConstraint(
        id="exclude_citations",
        kind=ConstraintKind.EXCLUSION,
        text="does not use citation-network edges",
        normalized_predicate="NOT uses(citation-network edges)",
    )


def test_negative_query_requires_exclusion_and_has_stable_fingerprint() -> None:
    query = DevQuery(
        query_id="dev-01",
        query="GNN paper ranking without citation edges",
        category=QueryCategory.NEGATIVE,
        topical_intent="GNN methods for scientific paper ranking",
        constraints=[_exclusion()],
        source="synthetic",
    )
    assert len(query.fingerprint()) == 64
    assert query.fingerprint() == query.model_copy(deep=True).fingerprint()


def test_negative_query_without_exclusion_is_rejected() -> None:
    with pytest.raises(ValidationError, match="require at least one exclusion"):
        DevQuery(
            query_id="dev-02",
            query="GNN paper ranking",
            category=QueryCategory.NEGATIVE,
            topical_intent="paper ranking",
            constraints=[DevConstraint(
                id="positive_topic",
                kind=ConstraintKind.POSITIVE,
                text="uses graph neural networks",
                normalized_predicate="uses(GNN)",
            )],
            source="synthetic",
        )


def test_exclusion_cannot_be_labeled_supported() -> None:
    with pytest.raises(ValidationError, match="invalid for exclusion"):
        AnnotationRecord(
            query_id="dev-01",
            paper_id="oa:W1",
            constraint_id="exclude_citations",
            constraint_kind=ConstraintKind.EXCLUSION,
            topical_grade=TopicalGrade.DIRECT,
            state=EvidenceState.SUPPORTED,
            annotator_id="a1",
        )


def test_non_deterministic_assertion_requires_locator() -> None:
    with pytest.raises(ValidationError, match="require an evidence locator"):
        AnnotationRecord(
            query_id="dev-01",
            paper_id="oa:W1",
            constraint_id="topic",
            constraint_kind=ConstraintKind.POSITIVE,
            topical_grade=TopicalGrade.SUBSTANTIAL,
            state=EvidenceState.SUPPORTED,
            annotator_id="a1",
        )


def test_violation_and_explicit_exclusion_require_real_quote() -> None:
    locator = EvidenceLocator(
        source_depth="full_text",
        source_url="https://content.openalex.org/works/W1.grobid-xml",
        section="Methods",
        tei_path="/*/*[2]/*[1]",
        quote="We use a citation graph.",
    )
    violation = AnnotationRecord(
        query_id="dev-01",
        paper_id="oa:W1",
        constraint_id="exclude_citations",
        constraint_kind=ConstraintKind.EXCLUSION,
        topical_grade=TopicalGrade.DIRECT,
        state=EvidenceState.VIOLATED,
        evidence=locator,
        annotator_id="a1",
    )
    explicit = violation.model_copy(update={"state": EvidenceState.EXPLICITLY_EXCLUDED})
    assert violation.evidence is not None
    assert explicit.state == EvidenceState.EXPLICITLY_EXCLUDED


def test_no_violation_found_is_unknown_like_and_needs_no_fake_quote() -> None:
    record = AnnotationRecord(
        query_id="dev-01",
        paper_id="oa:W2",
        constraint_id="exclude_citations",
        constraint_kind=ConstraintKind.EXCLUSION,
        topical_grade=TopicalGrade.SUBSTANTIAL,
        state=EvidenceState.NO_VIOLATION_FOUND,
        annotator_id="a1",
    )
    assert record.evidence is None


def test_duplicate_annotator_records_are_rejected() -> None:
    record = AnnotationRecord(
        query_id="dev-01",
        paper_id="oa:W2",
        constraint_id="exclude_citations",
        constraint_kind=ConstraintKind.EXCLUSION,
        topical_grade=TopicalGrade.SUBSTANTIAL,
        state=EvidenceState.UNKNOWN,
        annotator_id="a1",
    )
    with pytest.raises(ValueError, match="duplicate independent judgment"):
        validate_annotation_records([record, record])


def test_reliability_manifest_explicitly_allows_pending_human_gate() -> None:
    manifest = ReliabilityManifest(
        status="awaiting_human_labels",
        query_file_sha256="a" * 64,
        query_manifest_sha256="e" * 64,
        candidate_pool_sha256="f" * 64,
        pair_file_sha256="b" * 64,
        pair_key_map_sha256="c" * 64,
        rubric_sha256="d" * 64,
        annotator_count=0,
        pair_count=48,
        provider_scope="openalex_only",
    )
    assert manifest.status == "awaiting_human_labels"

