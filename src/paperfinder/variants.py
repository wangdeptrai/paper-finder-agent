"""Pipeline stages and variant orchestration: B4-ABS, B5-GENERIC, R0-REFINE.

The shared stages (plan, retrieve, abstract verification) produce a
``SearchSnapshot``. Every variant continues from that snapshot with its own
matched inspection budget, so the O3 comparison measures passage targeting and
not retrieval drift or resources. ``graph.py`` wires these stages together.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import httpx
from pydantic import BaseModel, Field

from .config import Settings
from .llm_client import make_llm_client
from .net import http_client
from .planner import plan_query
from .providers import search_all
from .query_plan import parse_query, retrieval_sub_queries
from .ranking import apply_retrieval_priors, fuse_ranks, rank_with_certificates
from .refine import InspectionWork, inspect_candidate
from .schemas import (
    ActionKind,
    ActionTrace,
    ConstraintKind,
    EvidenceState,
    Paper,
    ProviderStatus,
    QueryPlan,
    RunVariant,
)
from .verification import (
    apply_abstract_certificates,
    apply_metadata_certificates,
    verify_paper_abstract,
)

__all__ = ["BudgetTracker", "SearchSnapshot", "VariantOutcome", "run_variant_search"]

_UNRESOLVED = {
    EvidenceState.UNKNOWN,
    EvidenceState.UNREADABLE,
    EvidenceState.NO_VIOLATION_FOUND,
}
_STATUS_ORDER = {"ok": 0, "degraded": 1, "failed": 2}


class SearchSnapshot(BaseModel):
    """Frozen state after the stages every variant shares."""

    plan: QueryPlan
    papers: list[Paper]
    providers: list[ProviderStatus]
    raw_provider_payloads: dict[str, object] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    planner_calls: int = 0
    planner_tokens: int = 0
    abstract_calls: int = 0
    abstract_tokens: int = 0

    def snapshot_id(self) -> str:
        payload = self.model_dump_json(exclude={"raw_provider_payloads"})
        return "snap_" + hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclass
class BudgetTracker:
    """Matched-work budget for the inspection stage of one variant run (T17)."""

    max_fulltexts: int
    max_model_calls: int
    max_eval_tokens: int
    max_passages: int
    fulltexts_opened: int = 0
    model_calls: int = 0
    passages_judged: int = 0
    eval_tokens: int = 0
    entries: list[ActionTrace] = field(default_factory=list)

    @classmethod
    def from_settings(cls, settings: Settings) -> BudgetTracker:
        return cls(
            max_fulltexts=settings.max_fulltexts_per_run,
            max_model_calls=settings.max_inspection_calls_per_run,
            max_eval_tokens=settings.max_inspection_tokens_per_run,
            max_passages=settings.max_passages_per_doc,
        )

    def exhausted(self) -> bool:
        return (
            self.fulltexts_opened >= self.max_fulltexts
            or self.model_calls >= self.max_model_calls
            or self.eval_tokens >= self.max_eval_tokens
        )

    def absorb(self, work: InspectionWork) -> None:
        self.fulltexts_opened += work.fulltexts_opened
        self.model_calls += work.model_calls
        self.passages_judged += work.passages_judged
        self.eval_tokens += work.eval_tokens

    def trace(
        self,
        action: ActionKind,
        reason: str,
        candidate_ids: list[str],
        work: InspectionWork | None = None,
    ) -> None:
        """Record one action together with the work that action itself consumed."""

        work = work or InspectionWork()
        self.entries.append(
            ActionTrace(
                action=action,
                reason=reason,
                candidate_ids=candidate_ids,
                model_calls=work.model_calls,
                eval_tokens=work.eval_tokens,
                fulltexts_opened=work.fulltexts_opened,
                passages_judged=work.passages_judged,
            )
        )

    def snapshot(self) -> dict[str, int]:
        return {
            "fulltexts_opened": self.fulltexts_opened,
            "model_calls": self.model_calls,
            "passages_judged": self.passages_judged,
            "eval_tokens": self.eval_tokens,
            "max_fulltexts": self.max_fulltexts,
            "max_model_calls": self.max_model_calls,
            "max_passages": self.max_passages,
            "max_eval_tokens": self.max_eval_tokens,
        }


@dataclass
class VariantOutcome:
    plan: QueryPlan
    papers: list[Paper]
    providers: list[ProviderStatus]
    raw_provider_payloads: dict[str, object]
    action_trace: list[ActionTrace]
    warnings: list[str]
    budgets: dict[str, int]
    snapshot_id: str
    decisive_exclusions: list[dict] = field(default_factory=list)


def exclusion_ids(plan: QueryPlan) -> set[str]:
    return {c.id for c in plan.constraints if c.kind == ConstraintKind.EXCLUSION}


def decisive_exclusions(plan: QueryPlan, papers: list[Paper]) -> list[dict]:
    """Every exclusion the run decided, including papers ranked below the cut."""

    wanted = exclusion_ids(plan)
    return [
        {
            "canonical_id": paper.canonical_id,
            "title": paper.title,
            "constraint_id": certificate.constraint_id,
            "state": certificate.state.value,
            "rationale": certificate.rationale,
            "locator": certificate.locator.model_dump(mode="json") if certificate.locator else None,
        }
        for paper in papers
        for certificate in paper.certificates
        if certificate.constraint_id in wanted and certificate.state not in _UNRESOLVED
    ]


def unresolved_exclusions(paper: Paper, plan: QueryPlan) -> bool:
    """True when the paper has an exclusion whose state is not decided."""

    wanted = exclusion_ids(plan)
    return any(
        certificate.constraint_id in wanted and certificate.state in _UNRESOLVED
        for certificate in paper.certificates
    )


def _aggregate_providers(statuses: list[ProviderStatus]) -> list[ProviderStatus]:
    """One status per provider across all sub-queries: the worst one wins."""

    merged: dict[str, ProviderStatus] = {}
    for status in statuses:
        current = merged.get(status.provider)
        if current is None:
            merged[status.provider] = status.model_copy()
            continue
        candidates = current.candidates + status.candidates
        if _STATUS_ORDER[status.status] > _STATUS_ORDER[current.status]:
            current = status.model_copy()
        merged[status.provider] = current.model_copy(update={"candidates": candidates})
    return list(merged.values())


async def plan_stage(
    settings: Settings, llm, query: str, session: httpx.AsyncClient
) -> tuple[QueryPlan, int, int]:
    if settings.planner != "llm":
        return parse_query(query), 0, 0
    plan, work = await plan_query(llm, query, http_client=session)
    return plan, work.model_calls, work.eval_tokens


async def retrieve_stage(
    settings: Settings, plan: QueryPlan, session: httpx.AsyncClient
) -> tuple[list[Paper], list[ProviderStatus], dict[str, object], list[str]]:
    """Deterministic multi-query retrieval fused with RRF (research brief P2)."""

    sub_queries = retrieval_sub_queries(plan)
    results_by_query = [
        await search_all(settings, sub_query, client=session) for sub_query in sub_queries
    ]
    statuses = [result.status for results in results_by_query for result in results]
    providers = _aggregate_providers(statuses)
    warnings: list[str] = []
    if any(status.status != "ok" for status in providers):
        warnings.append(
            "One or more providers failed; results are degraded and the run "
            "artifact records the failure."
        )
    raw = {
        f"q{index}:{result.status.provider}": result.raw
        for index, results in enumerate(results_by_query)
        for result in results
    }
    papers = fuse_ranks([result.papers for results in results_by_query for result in results])
    papers = apply_retrieval_priors(papers, sub_queries[0])
    apply_metadata_certificates(plan, papers)
    return papers, providers, raw, warnings


async def verify_stage(
    llm, plan: QueryPlan, papers: list[Paper], session: httpx.AsyncClient
) -> tuple[str | None, int, int]:
    """Run B4-ABS over papers; returns (degraded warning, calls, eval tokens)."""

    failures: list[str] = []
    calls = tokens = 0
    for paper in papers:
        response, work, failure = await verify_paper_abstract(
            llm, plan, paper, http_client=session
        )
        calls += work.model_calls
        tokens += work.eval_tokens
        if response is None:
            # One flaky call must not abort the whole stage: record the
            # per-paper failure and keep verifying the remaining papers.
            failures.append(f"{paper.canonical_id}: {failure}")
        apply_abstract_certificates(
            paper,
            plan,
            response,
            model_digest=work.model_digest,
            prompt_sha256=work.prompt_sha256,
            failure_reason=failure or None,
        )
    if not failures:
        return None, calls, tokens
    warning = (
        "Local model unavailable or unreliable; affected certificates stay UNKNOWN. "
        f"{len(failures)} paper(s) unverified ({failures[0][:200]})."
    )
    return warning, calls, tokens


def _merge_inspection_certificates(paper: Paper, work: InspectionWork) -> None:
    if not work.certificates:
        return
    by_id = {certificate.constraint_id: certificate for certificate in paper.certificates}
    for certificate in work.certificates:
        existing = by_id.get(certificate.constraint_id)
        # A located violation or explicit exclusion overrides an unresolved state.
        if existing is None or existing.state in _UNRESOLVED:
            by_id[certificate.constraint_id] = certificate
    paper.certificates = list(by_id.values())


async def inspect_stage(
    settings: Settings,
    llm,
    plan: QueryPlan,
    papers: list[Paper],
    variant: RunVariant,
    session: httpx.AsyncClient,
    budgets: BudgetTracker,
    fulltext_cache: dict | None = None,
) -> None:
    """Inspect top candidates with unresolved exclusions under matched caps.

    Candidates without readable full text are recorded as UNREADABLE at no cost
    and do not use up one of the ``refine_top_k`` inspection slots.
    """

    ordered = rank_with_certificates(papers)
    topically_ok = [
        paper
        for paper in ordered
        if paper.topical_grade is not None and paper.topical_grade >= 2
    ]
    inspected = 0
    for paper in topically_ok or ordered:
        if inspected >= settings.refine_top_k:
            break
        if not unresolved_exclusions(paper, plan):
            continue
        if budgets.exhausted():
            budgets.trace(
                ActionKind.ABSTAIN_UNRESOLVED,
                "budget exhausted before full-text inspection",
                [paper.canonical_id],
            )
            break
        work = await inspect_candidate(
            session,
            settings,
            llm,
            paper,
            plan,
            targeting="refine" if variant == "refine" else "generic",
            max_passages=settings.max_passages_per_doc,
            max_chars=settings.max_passage_chars_per_doc,
            max_calls=budgets.max_model_calls - budgets.model_calls,
            fulltext_cache=fulltext_cache,
        )
        budgets.absorb(work)
        _merge_inspection_certificates(paper, work)
        if work.decisive_violation:
            action, reason = ActionKind.STOP_VERIFIED, "decisive violation located"
        elif work.unreadable:
            action, reason = ActionKind.ABSTAIN_UNRESOLVED, "full text unreadable"
        else:
            action, reason = (
                ActionKind.READ_DEEPER,
                "inspected accessible full text; exclusion unresolved",
            )
        if not work.unreadable:
            inspected += 1
        budgets.trace(action, reason, [paper.canonical_id], work)


async def widen_stage(
    settings: Settings,
    llm,
    plan: QueryPlan,
    papers: list[Paper],
    session: httpx.AsyncClient,
    budgets: BudgetTracker,
) -> list[Paper]:
    """SEARCH_WIDER: one follow-up page when confirmed violations dominate."""

    violated = [
        paper.canonical_id
        for paper in papers
        if any(certificate.state == EvidenceState.VIOLATED for certificate in paper.certificates)
    ]
    if len(violated) < 2 or budgets.exhausted():
        return papers
    # Topic-preserving by construction: the next result page of the same query.
    results = await search_all(
        settings, retrieval_sub_queries(plan)[0], client=session, page=2
    )
    found = fuse_ranks([result.papers for result in results])
    combined = fuse_ranks([papers, found])
    known = {paper.canonical_id for paper in papers}
    fresh_ids = {paper.canonical_id for paper in combined} - known
    fresh = [paper for paper in found if paper.canonical_id in fresh_ids]
    remaining = max(0, budgets.max_model_calls - budgets.model_calls)
    fresh = fresh[: min(settings.max_search_wider_candidates, remaining)]
    apply_metadata_certificates(plan, fresh)
    _warning, calls, tokens = await verify_stage(llm, plan, fresh, session)
    work = InspectionWork(model_calls=calls, eval_tokens=tokens)
    budgets.absorb(work)
    budgets.trace(
        ActionKind.SEARCH_WIDER,
        f"{len(violated)} confirmed violations dominate the pool; "
        "one topic-preserving follow-up round",
        [paper.canonical_id for paper in fresh],
        work,
    )
    return [*papers, *fresh]


async def build_snapshot(settings: Settings, query: str) -> SearchSnapshot:
    """Run only the shared stages and return the frozen state."""

    from .graph import build_search_graph

    graph = build_search_graph(settings)
    async with http_client(settings) as session:
        final = await graph.ainvoke(
            {
                "query": query,
                "limit": 1,
                "variant": "baseline_abs",
                "session": session,
                "llm": make_llm_client(settings),
                "budgets": BudgetTracker.from_settings(settings),
            }
        )
    return final["snapshot"]


async def run_variant_search(
    settings: Settings,
    query: str,
    limit: int,
    variant: RunVariant,
    *,
    snapshot: SearchSnapshot | None = None,
    fulltext_cache: dict | None = None,
) -> VariantOutcome:
    """Run one variant, optionally continuing from a shared snapshot."""

    from .graph import build_search_graph

    graph = build_search_graph(settings)
    async with http_client(settings) as session:
        state = {
            "query": query,
            "limit": limit,
            "variant": variant,
            "session": session,
            "llm": make_llm_client(settings),
            "budgets": BudgetTracker.from_settings(settings),
            "fulltext_cache": fulltext_cache,
        }
        if snapshot is not None:
            state["snapshot"] = snapshot
        final = await graph.ainvoke(state)
    shared: SearchSnapshot = final["snapshot"]
    budgets: BudgetTracker = final["budgets"]
    return VariantOutcome(
        plan=shared.plan,
        papers=final["ranked"],
        providers=shared.providers,
        raw_provider_payloads=shared.raw_provider_payloads,
        action_trace=budgets.entries,
        warnings=list(shared.warnings),
        budgets={
            **budgets.snapshot(),
            "planner_calls": shared.planner_calls,
            "planner_tokens": shared.planner_tokens,
            "abstract_model_calls": shared.abstract_calls,
            "abstract_eval_tokens": shared.abstract_tokens,
        },
        snapshot_id=shared.snapshot_id(),
        decisive_exclusions=decisive_exclusions(
            shared.plan, final.get("papers") or shared.papers
        ),
    )
