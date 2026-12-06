"""Typed B4-ABS prompt and evidence-safe response handling."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .evidence import sanitize_certificate
from .fulltext import TeiPassage
from .llm_client import OllamaClient
from .query_plan import paper_title_is_survey, survey_exclusion_constraints, venue_matches
from .schemas import (
    Constraint,
    ConstraintCertificate,
    ConstraintKind,
    EvidenceLocator,
    EvidenceState,
    Paper,
    QueryPlan,
)


class VerificationConstraint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64)
    kind: ConstraintKind
    text: str = Field(min_length=3, max_length=500)
    normalized_predicate: str = Field(min_length=3, max_length=500)
    deterministic: bool = False


class AbstractVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_query: str = Field(min_length=3, max_length=2000)
    topical_intent: str = Field(min_length=3, max_length=1000)
    paper_id: str = Field(min_length=2, max_length=300)
    title: str = Field(min_length=1, max_length=1000)
    abstract: str | None = Field(default=None, max_length=20000)
    abstract_url: str | None = None
    constraints: list[VerificationConstraint] = Field(min_length=1, max_length=12)


class AbstractDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    constraint_id: str = Field(min_length=1, max_length=64)
    constraint_kind: ConstraintKind
    state: EvidenceState
    rationale: str = Field(min_length=1, max_length=2000)
    confidence: float | None = Field(default=None, ge=0, le=1)
    evidence: EvidenceLocator | None = None


class AbstractVerificationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_query: str = Field(min_length=3, max_length=2000)
    paper_id: str = Field(min_length=2, max_length=300)
    topical_grade: int = Field(ge=0, le=3)
    decisions: list[AbstractDecision] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def unique_decisions(self) -> AbstractVerificationResponse:
        ids = [decision.constraint_id for decision in self.decisions]
        if len(ids) != len(set(ids)):
            raise ValueError("constraint decisions must be unique")
        return self


DOCTYPE_RATIONALE = "deterministic doctype check"
# Keeps prompt plus answer inside the model context; a longer prompt would be
# cut silently by the runner.
ABSTRACT_PROMPT_CHARS = 5000


def prompt_template_path() -> Path:
    return Path(__file__).resolve().parents[2] / "prompts" / "b4_abs_v1.txt"


def render_b4_abs_prompt(request: AbstractVerificationRequest) -> str:
    template = prompt_template_path().read_text(encoding="utf-8")
    return template.replace(
        "{{request_json}}",
        json.dumps(request.model_dump(mode="json"), ensure_ascii=False, indent=2),
    )


def sanitize_b4_abs_response(
    response: AbstractVerificationResponse,
    request: AbstractVerificationRequest,
    *,
    passages: tuple[TeiPassage, ...] = (),
) -> AbstractVerificationResponse:
    """Validate polarity/identity and downgrade invalid evidence to UNKNOWN."""

    if response.original_query != request.original_query or response.paper_id != request.paper_id:
        raise ValueError("response identity does not match request")
    expected = {constraint.id: constraint for constraint in request.constraints}
    if set(expected) != {decision.constraint_id for decision in response.decisions}:
        raise ValueError("response must contain exactly one decision per constraint")

    sanitized: list[AbstractDecision] = []
    for decision in response.decisions:
        constraint = expected[decision.constraint_id]
        if decision.constraint_kind != constraint.kind:
            raise ValueError(f"constraint kind mismatch for {decision.constraint_id}")
        positive_states = {
            EvidenceState.SUPPORTED,
            EvidenceState.CONTRADICTED,
            EvidenceState.UNKNOWN,
            EvidenceState.UNREADABLE,
        }
        exclusion_states = {
            EvidenceState.VIOLATED,
            EvidenceState.EXPLICITLY_EXCLUDED,
            EvidenceState.NO_VIOLATION_FOUND,
            EvidenceState.UNKNOWN,
            EvidenceState.UNREADABLE,
        }
        allowed = exclusion_states if constraint.kind == ConstraintKind.EXCLUSION else positive_states
        if decision.state not in allowed:
            raise ValueError(
                f"state {decision.state.value!r} is invalid for {constraint.kind.value} constraint"
            )
        certificate = ConstraintCertificate(
            constraint_id=decision.constraint_id,
            state=decision.state,
            locator=decision.evidence,
            rationale=decision.rationale,
        )
        # The model only ever saw the abstract, so an asserted semantic state
        # must be located there; any other claimed depth is unverifiable.
        if (
            not constraint.deterministic
            and certificate.locator is not None
            and certificate.locator.source_depth != "abstract"
        ):
            certificate = certificate.model_copy(update={"locator": None})
        clean, _ = sanitize_certificate(
            certificate,
            abstract=request.abstract,
            passages=passages,
            expected_source_url=request.abstract_url,
            deterministic=constraint.deterministic,
        )
        sanitized.append(
            decision.model_copy(
                update={"state": clean.state, "evidence": clean.locator, "rationale": clean.rationale}
            )
        )
    return response.model_copy(update={"decisions": sanitized})


def _doctype_survey_evidence(paper: Paper) -> str | None:
    """Deterministic survey-doctype signal (research brief P1).

    Returns the metadata evidence string when provider doctype metadata or the
    title lexicon marks the paper as a survey/review; None otherwise. This
    metadata signal has not been validated for this dataset and is not
    semantic verification.
    """

    doctype = (paper.doctype or "").lower()
    if doctype in {"review", "reviews", "surveyandpositionpaper"}:
        return f"provider doctype={paper.doctype}"
    if paper_title_is_survey(paper.title):
        return "title lexicon marks a survey/review/position paper"
    return None


def _metadata_certificate(constraint: Constraint, paper: Paper) -> ConstraintCertificate:
    """Decide one deterministic metadata constraint; missing metadata is UNKNOWN."""

    if constraint.id == "venue":
        wanted = constraint.normalized_predicate.split("==", 1)[-1].strip()
        if venue_matches(wanted, paper.venue, paper.doi):
            state = EvidenceState.SUPPORTED
        else:
            state = EvidenceState.UNKNOWN
        rationale = f"metadata venue={paper.venue}"
    else:
        threshold = int(constraint.normalized_predicate.rsplit(" ", 1)[-1])
        if paper.year is None:
            state = EvidenceState.UNKNOWN
        else:
            matches = (
                paper.year == threshold
                if constraint.id == "year_exact"
                else paper.year >= threshold
            )
            state = EvidenceState.SUPPORTED if matches else EvidenceState.CONTRADICTED
        rationale = f"metadata year={paper.year}"
    return ConstraintCertificate(constraint_id=constraint.id, state=state, rationale=rationale)


def apply_metadata_certificates(plan: QueryPlan, papers: list[Paper]) -> None:
    """Deterministic metadata checks; other exclusion states stay UNKNOWN."""

    survey_constraints = {constraint.id for constraint in survey_exclusion_constraints(plan)}
    for paper in papers:
        certificates: list[ConstraintCertificate] = []
        for constraint in plan.constraints:
            if constraint.deterministic:
                certificates.append(_metadata_certificate(constraint, paper))
            elif constraint.kind == ConstraintKind.EXCLUSION and constraint.id in survey_constraints:
                # Exclude-first cascade (research brief P4): survey doctype is
                # decidable from deterministic metadata, before any model call.
                evidence = _doctype_survey_evidence(paper)
                if evidence:
                    certificates.append(
                        ConstraintCertificate(
                            constraint_id=constraint.id,
                            state=EvidenceState.VIOLATED,
                            rationale=f"{DOCTYPE_RATIONALE}: {evidence}",
                        )
                    )
                else:
                    certificates.append(
                        ConstraintCertificate(
                            constraint_id=constraint.id,
                            state=EvidenceState.UNKNOWN,
                            rationale=(
                                "Provider doctype and title show no survey signal; "
                                "absence of a marker is not proof of satisfaction."
                            ),
                        )
                    )
            else:
                certificates.append(
                    ConstraintCertificate(
                        constraint_id=constraint.id,
                        state=EvidenceState.UNKNOWN,
                        rationale=(
                            "Metadata cannot decide this constraint, and a missing term "
                            "is never evidence."
                        ),
                    )
                )
        paper.certificates = certificates


def _topic_fallback(plan: QueryPlan) -> VerificationConstraint:
    return VerificationConstraint(
        id="topic_intent",
        kind=ConstraintKind.POSITIVE,
        text=plan.topical_intent[:500],
        normalized_predicate=f"about({plan.topical_intent})"[:500],
    )


def abstract_request_from(plan: QueryPlan, paper: Paper) -> AbstractVerificationRequest:
    """The model judges only semantic constraints; metadata is decided in code."""

    semantic = [
        VerificationConstraint(
            id=constraint.id,
            kind=constraint.kind,
            text=constraint.text,
            normalized_predicate=constraint.normalized_predicate,
            deterministic=constraint.deterministic,
        )
        for constraint in plan.constraints
        if not constraint.deterministic
    ]
    return AbstractVerificationRequest(
        original_query=plan.original_query,
        topical_intent=plan.topical_intent[:1000],
        paper_id=paper.canonical_id,
        title=paper.title[:1000],
        abstract=(
            paper.abstract[:ABSTRACT_PROMPT_CHARS] if paper.abstract else paper.abstract
        ),
        abstract_url=paper.url,
        # The prompt requires at least one constraint; topical intent acts as
        # the minimal positive constraint when there is nothing semantic.
        constraints=semantic or [_topic_fallback(plan)],
    )


@dataclass
class AbstractVerificationWork:
    model_calls: int = 0
    eval_tokens: int = 0
    succeeded: bool = False
    papers_verified: int = 0
    prompt_sha256: str | None = None
    model_digest: str | None = None


async def verify_paper_abstract(
    ollama: OllamaClient,
    plan: QueryPlan,
    paper: Paper,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> tuple[AbstractVerificationResponse | None, AbstractVerificationWork, str]:
    """Run one B4-ABS judgment; a failed call returns a visible degraded reason."""

    work = AbstractVerificationWork()
    request = abstract_request_from(plan, paper)
    prompt = render_b4_abs_prompt(request)
    result = await ollama.generate_json(prompt, client=http_client)
    work.model_calls = 1
    work.eval_tokens = result.eval_count or 0
    work.prompt_sha256 = result.prompt_sha256
    work.model_digest = result.model_digest
    if not result.ok or result.output is None:
        return None, work, f"verifier unavailable: {result.error_code}"
    try:
        response = AbstractVerificationResponse.model_validate(result.output)
        response = sanitize_b4_abs_response(response, request)
    except (ValueError, TypeError) as exc:
        return None, work, f"verifier response rejected: {exc}"
    work.succeeded = True
    work.papers_verified = 1
    return response, work, ""


def apply_abstract_certificates(
    paper: Paper,
    plan: QueryPlan,
    response: AbstractVerificationResponse | None,
    *,
    model_digest: str | None,
    failure_reason: str | None = None,
    prompt_sha256: str | None = None,
) -> None:
    """Merge one B4-ABS response into the paper's certificates (T13).

    Deterministic results are preserved: metadata certificates come from code,
    and a deterministic survey-doctype violation must never be replaced by a
    model decision or by a failed call.
    """

    paper.topical_grade = response.topical_grade if response is not None else None
    constraints = list(plan.constraints) or [_topic_fallback(plan)]
    decisions = {d.constraint_id: d for d in response.decisions} if response else {}
    existing = {certificate.constraint_id: certificate for certificate in paper.certificates}
    certificates: list[ConstraintCertificate] = []
    for constraint in constraints:
        previous = existing.get(constraint.id)
        if previous is not None and (
            constraint.deterministic or previous.rationale.startswith(DOCTYPE_RATIONALE)
        ):
            certificates.append(previous)
            continue
        decision = decisions.get(constraint.id)
        if decision is None:
            certificates.append(
                ConstraintCertificate(
                    constraint_id=constraint.id,
                    state=EvidenceState.UNKNOWN,
                    rationale=failure_reason or "no abstract verification decision",
                    prompt_sha256=prompt_sha256,
                    model_digest=model_digest,
                )
            )
            continue
        certificates.append(
            ConstraintCertificate(
                constraint_id=decision.constraint_id,
                state=decision.state,
                locator=decision.evidence,
                rationale=decision.rationale,
                prompt_sha256=prompt_sha256,
                model_digest=model_digest,
            )
        )
    paper.certificates = certificates
