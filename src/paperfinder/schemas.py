from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

RunVariant = Literal["baseline_abs", "generic_fulltext", "refine"]


class ConstraintKind(str, Enum):
    METADATA = "metadata"
    POSITIVE = "positive"
    EXCLUSION = "exclusion"


class EvidenceState(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    VIOLATED = "violated"
    EXPLICITLY_EXCLUDED = "explicitly_excluded"
    NO_VIOLATION_FOUND = "no_violation_found"
    UNKNOWN = "unknown"
    UNREADABLE = "unreadable"


class Constraint(BaseModel):
    id: str
    kind: ConstraintKind
    text: str
    normalized_predicate: str
    deterministic: bool = False


class QueryPlan(BaseModel):
    original_query: str
    topical_intent: str
    constraints: list[Constraint]
    parse_status: Literal["regex", "llm", "regex_fallback"] = "regex"
    parse_detail: str | None = None
    planner_prompt_sha256: str | None = None


class EvidenceLocator(BaseModel):
    source_depth: Literal["metadata", "abstract", "full_text"]
    source_url: str | None = None
    section: str | None = None
    page: int | None = None
    tei_path: str | None = None
    start_char: int | None = None
    end_char: int | None = None
    quote: str | None = None
    original_quote: str | None = None
    normalized_quote: str | None = None


class ConstraintCertificate(BaseModel):
    constraint_id: str
    state: EvidenceState
    locator: EvidenceLocator | None = None
    rationale: str
    inspection_query: str | None = None
    prompt_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    model_digest: str | None = None


class ActionKind(str, Enum):
    STOP_VERIFIED = "stop_verified"
    READ_DEEPER = "read_deeper"
    SEARCH_WIDER = "search_wider"
    ABSTAIN_UNRESOLVED = "abstain_unresolved"


class ActionTrace(BaseModel):
    """One bounded action with the features that caused it and its actual work."""

    action: ActionKind
    reason: str
    candidate_ids: list[str] = Field(default_factory=list)
    model_calls: int = Field(default=0, ge=0)
    eval_tokens: int = Field(default=0, ge=0)
    fulltexts_opened: int = Field(default=0, ge=0)
    passages_judged: int = Field(default=0, ge=0)


class FullTextAvailability(BaseModel):
    source: Literal["openalex"]
    tei_available: bool = False
    pdf_available: bool = False
    oa_url: str | None = None


class Paper(BaseModel):
    canonical_id: str
    title: str
    year: int | None = None
    authors: list[str] = Field(default_factory=list)
    venue: str | None = None
    abstract: str | None = None
    doi: str | None = None
    url: str | None = None
    source_ids: dict[str, str] = Field(default_factory=dict)
    source_ranks: dict[str, int] = Field(default_factory=dict)
    fulltext: FullTextAvailability | None = None
    rrf_score: float = 0.0
    topical_grade: int | None = Field(default=None, ge=0, le=3)
    # Deterministic provider metadata (P1/P3 research brief): publication
    # doctype and citation count. Never treated as semantic verification.
    doctype: str | None = None
    citation_count: int | None = Field(default=None, ge=0)
    certificates: list[ConstraintCertificate] = Field(default_factory=list)


class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    limit: int = Field(default=10, ge=1, le=20)
    variant: RunVariant = "baseline_abs"

    @field_validator("query")
    @classmethod
    def normalize_query(cls, value: str) -> str:
        return " ".join(value.split())


class ProviderStatus(BaseModel):
    provider: str
    status: Literal["ok", "degraded", "failed"]
    detail: str | None = None
    candidates: int = 0


class SearchResponse(BaseModel):
    run_id: str
    query_plan: QueryPlan
    papers: list[Paper]
    providers: list[ProviderStatus]
    warnings: list[str] = Field(default_factory=list)
    replay_url: str
    snapshot_id: str | None = None
    variant: RunVariant = "baseline_abs"
    budget_profile: str = "p1_matched"
    action_trace: list[ActionTrace] = Field(default_factory=list)

