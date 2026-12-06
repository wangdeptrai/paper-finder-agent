"""Strict schemas for the human/model reliability development set."""

from __future__ import annotations

import hashlib
import json
from enum import IntEnum, StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .schemas import ConstraintKind, EvidenceLocator, EvidenceState


class QueryCategory(StrEnum):
    SIMPLE_SEMANTIC = "simple_semantic"
    NAVIGATIONAL = "navigational"
    METADATA = "metadata"
    COMPOSITIONAL = "compositional"
    NEGATIVE = "negative"
    EMERGING = "emerging"


class TopicalGrade(IntEnum):
    IRRELEVANT = 0
    MARGINAL = 1
    SUBSTANTIAL = 2
    DIRECT = 3


class AdjudicationStatus(StrEnum):
    INDEPENDENT = "independent"
    ADJUDICATED = "adjudicated"
    UNRESOLVED = "unresolved"


class DevConstraint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    kind: ConstraintKind
    text: str = Field(min_length=3, max_length=500)
    normalized_predicate: str = Field(min_length=3, max_length=500)
    deterministic: bool = False


class DevQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    query: str = Field(min_length=3, max_length=2000)
    category: QueryCategory
    topical_intent: str = Field(min_length=3, max_length=1000)
    constraints: list[DevConstraint] = Field(min_length=1, max_length=12)
    source: Literal["researcher", "synthetic", "adapted"]

    @model_validator(mode="after")
    def unique_constraint_ids(self) -> DevQuery:
        ids = [constraint.id for constraint in self.constraints]
        if len(ids) != len(set(ids)):
            raise ValueError("constraint IDs must be unique within a query")
        if self.category == QueryCategory.NEGATIVE and not any(
            constraint.kind == ConstraintKind.EXCLUSION for constraint in self.constraints
        ):
            raise ValueError("negative queries require at least one exclusion constraint")
        return self

    def fingerprint(self) -> str:
        canonical = json.dumps(self.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class AnnotationRecord(BaseModel):
    """One blinded human judgment for one paper and one hard constraint."""

    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    paper_id: str = Field(min_length=2, max_length=300)
    constraint_id: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    constraint_kind: ConstraintKind
    deterministic: bool = False
    topical_grade: TopicalGrade
    state: EvidenceState
    evidence: EvidenceLocator | None = None
    annotator_id: str = Field(min_length=1, max_length=100)
    adjudication_status: AdjudicationStatus = AdjudicationStatus.INDEPENDENT
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_state_for_constraint(self) -> AnnotationRecord:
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
        allowed = positive_states if self.constraint_kind != ConstraintKind.EXCLUSION else exclusion_states
        if self.state not in allowed:
            raise ValueError(
                f"state {self.state.value!r} is invalid for {self.constraint_kind.value} constraint"
            )

        asserted = {
            EvidenceState.SUPPORTED,
            EvidenceState.CONTRADICTED,
            EvidenceState.VIOLATED,
            EvidenceState.EXPLICITLY_EXCLUDED,
        }
        if self.state in asserted and self.evidence is None and not self.deterministic:
            raise ValueError("asserted non-deterministic states require an evidence locator")
        if self.state == EvidenceState.EXPLICITLY_EXCLUDED and self.evidence is None:
            raise ValueError("explicit exclusion requires direct evidence")
        return self


class DevPair(BaseModel):
    """Canonical paper/constraint input shown to annotators."""

    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    paper_id: str = Field(min_length=2, max_length=300)
    title: str = Field(min_length=1, max_length=1000)
    abstract: str | None = Field(default=None, max_length=20000)
    constraint: DevConstraint
    fulltext_available: bool = False
    source_hidden: bool = True


class ReliabilityManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["dev-reliability/1.0"] = "dev-reliability/1.0"
    status: Literal["draft", "awaiting_human_labels", "complete"] = "draft"
    query_file_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    query_manifest_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    candidate_pool_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    pair_file_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    pair_key_map_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    rubric_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    prompt_template_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    model_digests: list[str] = Field(default_factory=list)
    annotator_count: int = Field(ge=0, le=10)
    pair_count: int = Field(ge=1)
    provider_scope: str = Field(min_length=1, max_length=100)
    annotation_count: int = Field(default=0, ge=0)
    notes: str | None = Field(default=None, max_length=2000)


def validate_annotation_records(records: list[AnnotationRecord]) -> None:
    """Reject duplicate judgments from the same annotator for one pair."""
    seen: set[tuple[str, str, str, str]] = set()
    for record in records:
        key = (record.query_id, record.paper_id, record.constraint_id, record.annotator_id)
        if key in seen:
            raise ValueError(f"duplicate independent judgment for {key}")
        seen.add(key)

