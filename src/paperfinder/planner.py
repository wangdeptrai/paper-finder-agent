"""Query planning: local-model constraint extraction with a deterministic guard.

The model only proposes constraints. Every proposal must be grounded in the
request text, regex year constraints stay authoritative, and any failure falls
back to the regex plan. The original query is never rewritten: it remains the
topical intent that drives retrieval.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .llm_client import OllamaClient
from .passages import content_tokens
from .query_plan import parse_query
from .schemas import Constraint, ConstraintKind, QueryPlan

# A proposed phrase is kept only when this share of its content words occurs in
# the request.
_MIN_GROUNDING = 0.6
_MAX_PHRASES = 2
_NEGATION_CUE = re.compile(
    r"\b(?:excluding|exclude|excludes|without|not|no|never|other than|except|rather than|"
    r"instead of|avoid|avoids|avoiding)\b",
    re.IGNORECASE,
)
_LEADING_NEGATION = re.compile(
    r"^(?:(?:excluding|exclude|without|not|no|never|do not|does not|that do not|using|use|uses|"
    r"rely on|relying on)\s+)+",
    re.IGNORECASE,
)


class PlannerOutput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    year_from: int | None = Field(default=None, ge=1900, le=2100)
    year_exact: int | None = Field(default=None, ge=1900, le=2100)
    venue: str | None = Field(default=None, max_length=120)
    must_have: list[str] = Field(default_factory=list, max_length=8)
    must_not: list[str] = Field(default_factory=list, max_length=8)


@dataclass
class PlanningWork:
    model_calls: int = 0
    eval_tokens: int = 0


def planner_prompt_path() -> Path:
    return Path(__file__).resolve().parents[2] / "prompts" / "query_plan_v1.txt"


def render_planner_prompt(query: str) -> str:
    template = planner_prompt_path().read_text(encoding="utf-8")
    return template.replace("{{request_json}}", json.dumps({"request": query}, ensure_ascii=False))


def _grounded(phrase: str, query: str) -> bool:
    tokens = content_tokens(phrase)
    if not tokens:
        return False
    query_tokens = {token.removesuffix("s") for token in content_tokens(query)}
    hits = sum(1 for token in tokens if token.removesuffix("s") in query_tokens)
    return hits / len(tokens) >= _MIN_GROUNDING


def _clean_phrases(phrases: list[str], query: str) -> list[str]:
    cleaned: list[str] = []
    for phrase in phrases:
        text = _LEADING_NEGATION.sub("", " ".join(str(phrase).split())).strip(" .,;\"'")
        if not 3 <= len(text) <= 300 or not _grounded(text, query):
            continue
        if text.lower() not in {item.lower() for item in cleaned}:
            cleaned.append(text)
    return cleaned[:_MAX_PHRASES]


def merge_plan(query: str, proposal: PlannerOutput) -> QueryPlan:
    """Combine a model proposal with the regex plan under the grounding rules."""

    regex_plan = parse_query(query)
    regex_by_id = {constraint.id: constraint for constraint in regex_plan.constraints}
    constraints: list[Constraint] = []

    if "year_after" in regex_by_id:
        constraints.append(regex_by_id["year_after"])
    elif proposal.year_exact is not None and str(proposal.year_exact) in query:
        constraints.append(
            Constraint(
                id="year_exact",
                kind=ConstraintKind.METADATA,
                text=f"published in {proposal.year_exact}",
                normalized_predicate=f"year == {proposal.year_exact}",
                deterministic=True,
            )
        )
    elif proposal.year_from is not None and str(proposal.year_from) in query:
        constraints.append(
            Constraint(
                id="year_after",
                kind=ConstraintKind.METADATA,
                text=f"published from {proposal.year_from} onward",
                normalized_predicate=f"year >= {proposal.year_from}",
                deterministic=True,
            )
        )

    venue = (proposal.venue or "").strip()
    if venue and re.search(rf"(?<![A-Za-z]){re.escape(venue)}(?![A-Za-z])", query, re.IGNORECASE):
        constraints.append(
            Constraint(
                id="venue",
                kind=ConstraintKind.METADATA,
                text=f"published at {venue}",
                normalized_predicate=f"venue == {venue}",
                deterministic=True,
            )
        )

    exclusions = _clean_phrases(proposal.must_not, query) if _NEGATION_CUE.search(query) else []
    if exclusions:
        for index, phrase in enumerate(exclusions, 1):
            constraints.append(
                Constraint(
                    id=f"exclude_{index}",
                    kind=ConstraintKind.EXCLUSION,
                    text=f"exclude papers that use {phrase}",
                    normalized_predicate=f"NOT uses({phrase})",
                )
            )
    else:
        # Never lose an exclusion the deterministic parser can see.
        constraints.extend(c for c in regex_plan.constraints if c.kind == ConstraintKind.EXCLUSION)

    excluded_text = " ".join(
        c.normalized_predicate.lower() for c in constraints if c.kind == ConstraintKind.EXCLUSION
    )
    positives = [
        phrase
        for phrase in _clean_phrases(proposal.must_have, query)
        if phrase.lower() not in excluded_text
    ]
    for index, phrase in enumerate(positives, 1):
        constraints.append(
            Constraint(
                id=f"positive_{index}",
                kind=ConstraintKind.POSITIVE,
                text=f"is about {phrase}",
                normalized_predicate=f"about({phrase})",
            )
        )
    return QueryPlan(
        original_query=query,
        topical_intent=query,
        constraints=constraints,
        parse_status="llm",
    )


async def plan_query(
    llm: OllamaClient,
    query: str,
    *,
    http_client: httpx.AsyncClient | None = None,
) -> tuple[QueryPlan, PlanningWork]:
    """Plan one query; any model or schema failure yields the regex plan."""

    result = await llm.generate_json(render_planner_prompt(query), client=http_client)
    work = PlanningWork(model_calls=1, eval_tokens=result.eval_count or 0)

    def fallback(reason: str) -> QueryPlan:
        return parse_query(query).model_copy(
            update={
                "parse_status": "regex_fallback",
                "parse_detail": reason[:300],
                "planner_prompt_sha256": result.prompt_sha256,
            }
        )

    if not result.ok or result.output is None:
        return fallback(f"planner unavailable: {result.error_code}"), work
    try:
        proposal = PlannerOutput.model_validate(result.output)
        plan = merge_plan(query, proposal)
    except (ValidationError, ValueError) as exc:
        return fallback(f"planner output rejected: {exc}"), work
    return plan.model_copy(update={"planner_prompt_sha256": result.prompt_sha256}), work
