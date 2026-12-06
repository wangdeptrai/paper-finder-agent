import pytest

from paperfinder.evidence import sanitize_certificate, validate_locator
from paperfinder.fulltext import TeiPassage
from paperfinder.schemas import (
    ConstraintCertificate,
    ConstraintKind,
    EvidenceLocator,
    EvidenceState,
)
from paperfinder.verification import (
    AbstractVerificationRequest,
    VerificationConstraint,
    render_b4_abs_prompt,
    sanitize_b4_abs_response,
)


def test_abstract_quote_is_validated_and_preserves_original() -> None:
    locator = EvidenceLocator(
        source_depth="abstract",
        source_url="https://example.test/abstract",
        quote="We use\n a citation graph.",
    )
    result = validate_locator(
        locator,
        abstract="The method. We use a citation graph. Results follow.",
        expected_source_url="https://example.test/abstract",
    )
    assert result.valid
    assert result.original_quote == "We use\n a citation graph."
    assert result.normalized_quote == "We use a citation graph."
    assert result.locator is not None and result.locator.original_quote is not None


def test_invalid_quote_downgrades_asserted_certificate_to_unknown() -> None:
    certificate = ConstraintCertificate(
        constraint_id="topic",
        state=EvidenceState.SUPPORTED,
        locator=EvidenceLocator(
            source_depth="abstract",
            source_url="https://example.test/abstract",
            quote="invented sentence",
        ),
        rationale="model claim",
    )
    clean, validation = sanitize_certificate(
        certificate,
        abstract="The supplied abstract does not contain that sentence.",
    )
    assert not validation.valid
    assert clean.state == EvidenceState.UNKNOWN
    assert clean.locator is None


def test_fulltext_quote_requires_matching_tei_path() -> None:
    passage = TeiPassage(section="Methods", tei_path="/TEI/text/body/div/p", text="We use a citation graph.")
    locator = EvidenceLocator(
        source_depth="full_text",
        source_url="https://example.test/fulltext",
        tei_path=passage.tei_path,
        quote="We use a citation graph.",
    )
    assert validate_locator(locator, passages=(passage,)).valid


def test_b4_abs_prompt_preserves_query_and_constraints() -> None:
    request = AbstractVerificationRequest(
        original_query="RAG methods excluding citation graphs",
        topical_intent="RAG for scientific search",
        paper_id="paper-abc",
        title="Example",
        abstract="We retrieve scientific evidence.",
        abstract_url="https://example.test/abstract",
        constraints=[
            VerificationConstraint(
                id="exclude_graph",
                kind=ConstraintKind.EXCLUSION,
                text="does not use citation graphs",
                normalized_predicate="NOT uses(citation_graph)",
            )
        ],
    )
    prompt = render_b4_abs_prompt(request)
    assert request.original_query in prompt
    assert "exclude_graph" in prompt


def test_b4_abs_rejects_wrong_polarity() -> None:
    request = AbstractVerificationRequest(
        original_query="query",
        topical_intent="topic",
        paper_id="paper-abc",
        title="Example",
        abstract="A citation graph is used.",
        abstract_url="https://example.test/abstract",
        constraints=[
            VerificationConstraint(
                id="exclude_graph",
                kind=ConstraintKind.EXCLUSION,
                text="does not use citation graphs",
                normalized_predicate="NOT uses(citation_graph)",
            )
        ],
    )
    raw = {
        "original_query": "query",
        "paper_id": "paper-abc",
        "topical_grade": 3,
        "decisions": [
            {
                "constraint_id": "exclude_graph",
                "constraint_kind": "exclusion",
                "state": "supported",
                "rationale": "wrong polarity",
                "evidence": None,
            }
        ],
    }
    from paperfinder.verification import AbstractVerificationResponse

    with pytest.raises(ValueError, match="invalid"):
        sanitize_b4_abs_response(AbstractVerificationResponse.model_validate(raw), request)
