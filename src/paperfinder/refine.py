"""REFINE: disqualifier construction and refutation-first full-text inspection.

T15: disqualifier queries are derived deterministically from the exclusion
constraint only — an expansion may never introduce a new positive or negative
predicate. T16: inspection asks the local verifier for a located violation,
an explicit author-stated exclusion, or UNKNOWN; absence of a hit is never
satisfaction. T14: the same pipeline with ``targeting="generic"`` implements
the B5-GENERIC control under identical budgets.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .config import Settings
from .evidence import validate_locator
from .fulltext import FullTextFetchResult, TeiPassage, fetch_openalex_tei
from .llm_client import OllamaClient
from .passages import content_tokens, rank_passages
from .query_plan import retrieval_sub_queries
from .schemas import (
    Constraint,
    ConstraintCertificate,
    ConstraintKind,
    EvidenceLocator,
    EvidenceState,
    Paper,
    QueryPlan,
)

_NEGATION_WORDS = frozenset(["not", "no", "without", "exclude", "excluding", "never", "lack", "lacks"])

_FORBIDDEN_PREFIX = re.compile(r"^(?:NOT|!)\s*", re.IGNORECASE)


def _forbidden_phrase(constraint: Constraint) -> str | None:
    """Extract the forbidden concept from a normalized exclusion predicate."""

    predicate = constraint.normalized_predicate.strip()
    match = re.search(r"\((.+)\)", predicate)
    phrase = match.group(1) if match else predicate
    phrase = _FORBIDDEN_PREFIX.sub("", phrase).strip().strip("\"'")
    phrase = " ".join(word for word in phrase.split() if word.lower() not in _NEGATION_WORDS)
    return phrase or None


@dataclass(frozen=True)
class DisqualifierQuery:
    constraint_id: str
    query: str
    index: int  # 1 = canonical, 2 = compact implementation expansion


def build_disqualifiers(plan: QueryPlan, *, max_per_constraint: int = 2) -> list[DisqualifierQuery]:
    """At most two domain-preserving disqualifier queries per exclusion (T15)."""

    disqualifiers: list[DisqualifierQuery] = []
    for constraint in plan.constraints:
        if constraint.kind != ConstraintKind.EXCLUSION:
            continue
        phrase = _forbidden_phrase(constraint)
        if not phrase:
            continue
        disqualifiers.append(DisqualifierQuery(constraint.id, phrase, 1))
        tokens = content_tokens(phrase)
        if len(tokens) > 1:
            # Morphological expansion only: singularized content tokens in
            # original order. No new concept, therefore no new predicate.
            expanded = " ".join(token.removesuffix("s") for token in tokens)
            if expanded != phrase:
                disqualifiers.append(DisqualifierQuery(constraint.id, expanded, 2))
    return [d for d in disqualifiers if d.index <= max_per_constraint]


class FullTextDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    constraint_id: str = Field(min_length=1, max_length=64)
    state: EvidenceState
    rationale: str = Field(min_length=1, max_length=2000)
    confidence: float | None = Field(default=None, ge=0, le=1)
    evidence: EvidenceLocator | None = None


class FullTextInspectionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    paper_id: str = Field(min_length=2, max_length=300)
    decisions: list[FullTextDecision] = Field(min_length=1, max_length=12)


@dataclass
class InspectionWork:
    """Actual work counters for matched-work accounting (T17)."""

    fulltexts_opened: int = 0
    passages_judged: int = 0
    model_calls: int = 0
    eval_tokens: int = 0
    decisive_violation: bool = False
    unreadable: bool = False
    certificates: list[ConstraintCertificate] = field(default_factory=list)


def fulltext_prompt_template_path() -> Path:
    return Path(__file__).resolve().parents[2] / "prompts" / "ft_exclusion_v1.txt"


def render_ft_exclusion_prompt(
    *,
    paper: Paper,
    original_query: str,
    constraints: list[Constraint],
    inspection_query: str | None,
    passages: list[tuple[str, str]],
) -> str:
    template = fulltext_prompt_template_path().read_text(encoding="utf-8")
    return template.replace("{{request_json}}", json.dumps({
        "paper_id": paper.canonical_id,
        "title": paper.title,
        "original_query": original_query,
        "exclusion_constraints": [
            {
                "constraint_id": constraint.id,
                "text": constraint.text,
                "normalized_predicate": constraint.normalized_predicate,
            }
            for constraint in constraints
        ],
        "inspection_query": inspection_query,
        "passages": [
            {"passage_id": passage_id, "text": text} for passage_id, text in passages
        ],
    }, ensure_ascii=False, indent=2))


def _parse_inspection_response(raw: dict, paper: Paper) -> FullTextInspectionResponse:
    response = FullTextInspectionResponse.model_validate(raw)
    if response.paper_id != paper.canonical_id:
        raise ValueError("response paper_id does not match inspected paper")
    ids = [decision.constraint_id for decision in response.decisions]
    if len(ids) != len(set(ids)):
        raise ValueError("decisions must contain unique constraint ids")
    return response


def _exclusion_certificate(
    decision: FullTextDecision,
    passages: list[tuple[str, TeiPassage]],
    prompt_sha256: str | None,
    model_digest: str | None,
    inspection_query: str | None,
    source_url: str | None = None,
) -> ConstraintCertificate | None:
    """Typed, evidence-safe certificate for one exclusion decision.

    The model never sees (and cannot fabricate) the TEI URL: it is bound to
    the fetch result here before validation, so an asserted state must still
    quote an exact substring of the supplied passage at the claimed tei_path.
    """

    if decision.state not in {
        EvidenceState.VIOLATED,
        EvidenceState.EXPLICITLY_EXCLUDED,
        EvidenceState.NO_VIOLATION_FOUND,
        EvidenceState.UNKNOWN,
        EvidenceState.UNREADABLE,
    }:
        return None
    certificate = ConstraintCertificate(
        constraint_id=decision.constraint_id,
        state=decision.state,
        locator=decision.evidence,
        rationale=decision.rationale,
        inspection_query=inspection_query,
        prompt_sha256=prompt_sha256,
        model_digest=model_digest,
    )
    if decision.state in {EvidenceState.NO_VIOLATION_FOUND, EvidenceState.UNKNOWN, EvidenceState.UNREADABLE}:
        # Unresolved states never require (and must not fake) a locator.
        return certificate.model_copy(update={"locator": None})
    supplied: dict[str, TeiPassage] = {pid: passage for pid, passage in passages}
    locator = decision.evidence
    if locator is None or locator.source_depth != "full_text" or not locator.tei_path:
        return certificate.model_copy(
            update={
                "state": EvidenceState.UNKNOWN,
                "locator": None,
                "rationale": "invalid evidence downgraded: missing full-text locator",
            }
        )
    passage = supplied.get(locator.tei_path)
    if passage is None:
        return certificate.model_copy(
            update={
                "state": EvidenceState.UNKNOWN,
                "locator": None,
                "rationale": "invalid evidence downgraded: unknown tei_path",
            }
        )
    bound = locator.model_copy(update={"source_url": source_url or locator.source_url})
    validation = validate_locator(
        bound, passages=[passage], expected_source_url=source_url
    )
    if not validation.valid:
        return certificate.model_copy(
            update={
                "state": EvidenceState.UNKNOWN,
                "locator": None,
                "rationale": f"invalid evidence downgraded: {validation.reason}",
            }
        )
    return certificate.model_copy(update={"locator": validation.locator})


async def inspect_candidate(
    http_client: httpx.AsyncClient,
    settings: Settings,
    ollama: OllamaClient,
    paper: Paper,
    plan: QueryPlan,
    *,
    targeting: str,  # "refine" or "generic"
    max_passages: int,
    max_chars: int,
    max_calls: int | None = None,
    fulltext_cache: dict[str, FullTextFetchResult] | None = None,
) -> InspectionWork:
    """Inspect one candidate's OA full text for disqualifying evidence (T16)."""

    work = InspectionWork()
    exclusions = [c for c in plan.constraints if c.kind == ConstraintKind.EXCLUSION]
    if not exclusions:
        return work
    disqualifiers = build_disqualifiers(plan) if targeting == "refine" else []
    cache_key = paper.canonical_id
    fetch = fulltext_cache.get(cache_key) if fulltext_cache is not None else None
    if fetch is None:
        fetch = await fetch_openalex_tei(http_client, settings, paper)
        if fulltext_cache is not None:
            fulltext_cache[cache_key] = fetch
    if fetch.status != "ok" or not fetch.passages:
        work.unreadable = True
        work.certificates = [
            ConstraintCertificate(
                constraint_id=constraint.id,
                state=EvidenceState.UNREADABLE,
                rationale=f"full text {fetch.status}: {fetch.detail or 'no passages'}",
            )
            for constraint in exclusions
        ]
        return work
    work.fulltexts_opened = 1
    for constraint in exclusions:
        if max_calls is not None and work.model_calls >= max_calls:
            break
        if targeting == "refine":
            queries = [d.query for d in disqualifiers if d.constraint_id == constraint.id]
        else:
            # B5-GENERIC: same passage budget, topical query, no disqualifier
            # targeting. The exclusion clause is stripped, otherwise the control
            # would be steered towards the forbidden concept as well.
            queries = retrieval_sub_queries(plan)[:1]
        ranked = rank_passages(
            fetch.passages, queries, max_passages=max_passages, max_chars=max_chars
        )
        if not ranked:
            work.certificates.append(ConstraintCertificate(
                constraint_id=constraint.id,
                state=EvidenceState.NO_VIOLATION_FOUND,
                rationale="no inspectable passages in accessible full text",
            ))
            continue
        work.passages_judged += len(ranked)
        prompt = render_ft_exclusion_prompt(
            paper=paper,
            original_query=plan.original_query,
            constraints=exclusions,
            inspection_query=queries[0] if queries else None,
            passages=[(r.passage.tei_path, r.passage.text) for r in ranked],
        )
        result = await ollama.generate_json(prompt, client=http_client)
        work.model_calls += 1
        work.eval_tokens += result.eval_count or 0
        supplied = [(r.passage.tei_path, r.passage) for r in ranked]
        if not result.ok or result.output is None:
            work.certificates.append(ConstraintCertificate(
                constraint_id=constraint.id,
                state=EvidenceState.UNKNOWN,
                rationale=f"verifier unavailable: {result.error_code}",
                prompt_sha256=result.prompt_sha256,
                model_digest=result.model_digest,
                inspection_query=queries[0] if queries else None,
            ))
            continue
        try:
            response = _parse_inspection_response(result.output, paper)
        except (ValueError, TypeError) as exc:
            work.certificates.append(ConstraintCertificate(
                constraint_id=constraint.id,
                state=EvidenceState.UNKNOWN,
                rationale=f"verifier response rejected: {exc}",
                prompt_sha256=result.prompt_sha256,
                model_digest=result.model_digest,
                inspection_query=queries[0] if queries else None,
            ))
            continue
        for decision in response.decisions:
            if decision.constraint_id != constraint.id:
                continue
            certificate = _exclusion_certificate(
                decision,
                supplied,
                result.prompt_sha256,
                result.model_digest,
                queries[0] if queries else None,
                source_url=fetch.source_url,
            )
            if certificate is not None:
                work.certificates.append(certificate)
            if certificate is not None and certificate.state == EvidenceState.VIOLATED:
                work.decisive_violation = True
        if work.decisive_violation:
            break  # one decisive valid violation ends candidate inspection
    return work
