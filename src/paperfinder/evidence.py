"""Evidence quote and locator validation for model-generated certificates."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .fulltext import TeiPassage
from .schemas import ConstraintCertificate, EvidenceLocator, EvidenceState


def normalize_quote(text: str) -> str:
    """Normalize line breaks and repeated whitespace without changing wording."""

    return " ".join(text.split()).strip()


@dataclass(frozen=True)
class EvidenceValidation:
    valid: bool
    original_quote: str | None
    normalized_quote: str | None
    reason: str | None = None
    locator: EvidenceLocator | None = None


def validate_locator(
    locator: EvidenceLocator | None,
    *,
    abstract: str | None = None,
    passages: Iterable[TeiPassage] = (),
    expected_source_url: str | None = None,
) -> EvidenceValidation:
    """Validate depth, URL, and exact normalized quote against supplied evidence."""

    if locator is None:
        return EvidenceValidation(False, None, None, "missing locator")
    quote = locator.quote
    if not quote or not quote.strip():
        return EvidenceValidation(False, quote, None, "missing quote")
    normalized = normalize_quote(quote)
    if not normalized:
        return EvidenceValidation(False, quote, normalized, "empty normalized quote")
    if expected_source_url and locator.source_url != expected_source_url:
        return EvidenceValidation(False, quote, normalized, "source URL does not match expected URL")

    source = ""
    matched_path: str | None = None
    if locator.source_depth == "abstract":
        if not locator.source_url:
            return EvidenceValidation(False, quote, normalized, "abstract locator requires source URL")
        source = normalize_quote(abstract or "")
        if normalized not in source:
            return EvidenceValidation(False, quote, normalized, "quote is not an abstract substring")
    elif locator.source_depth == "full_text":
        if not locator.source_url:
            return EvidenceValidation(False, quote, normalized, "full-text locator requires source URL")
        for passage in passages:
            if locator.tei_path and passage.tei_path != locator.tei_path:
                continue
            candidate = normalize_quote(passage.text)
            if normalized in candidate:
                matched_path = passage.tei_path
                source = candidate
                break
        if not source:
            return EvidenceValidation(False, quote, normalized, "quote is not a supplied TEI substring")
        if locator.tei_path and matched_path != locator.tei_path:
            return EvidenceValidation(False, quote, normalized, "TEI locator path did not match")
    elif locator.source_depth == "metadata":
        if locator.quote and not locator.source_url:
            return EvidenceValidation(False, quote, normalized, "metadata quote requires source URL")
    else:
        return EvidenceValidation(False, quote, normalized, "unsupported source depth")

    updated = locator.model_copy(
        update={"original_quote": quote, "normalized_quote": normalized}
    )
    return EvidenceValidation(True, quote, normalized, locator=updated)


def sanitize_certificate(
    certificate: ConstraintCertificate,
    *,
    abstract: str | None = None,
    passages: Iterable[TeiPassage] = (),
    expected_source_url: str | None = None,
    deterministic: bool = False,
) -> tuple[ConstraintCertificate, EvidenceValidation]:
    """Downgrade unsupported asserted states to UNKNOWN rather than trusting text."""

    asserted = {
        EvidenceState.SUPPORTED,
        EvidenceState.CONTRADICTED,
        EvidenceState.VIOLATED,
        EvidenceState.EXPLICITLY_EXCLUDED,
    }
    if deterministic and certificate.locator is None:
        validation = EvidenceValidation(True, None, None, "deterministic metadata")
    else:
        validation = validate_locator(
            certificate.locator,
            abstract=abstract,
            passages=passages,
            expected_source_url=expected_source_url,
        )
    # Unresolved states carry no locator: a model-supplied one proves nothing.
    if certificate.state not in asserted:
        return certificate.model_copy(update={"locator": None}), validation
    if certificate.state in asserted and not validation.valid:
        downgraded = certificate.model_copy(
            update={
                "state": EvidenceState.UNKNOWN,
                "locator": None,
                "rationale": f"invalid evidence downgraded: {validation.reason}",
            }
        )
        return downgraded, validation
    if validation.valid and validation.locator is not None:
        return certificate.model_copy(update={"locator": validation.locator}), validation
    return certificate, validation
