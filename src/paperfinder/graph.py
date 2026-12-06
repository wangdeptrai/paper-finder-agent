"""LangGraph orchestration of the bounded paper-finding agent.

    plan -> retrieve -> certify -> [inspect -> [widen]] -> rank

A run that receives a shared snapshot skips the first three nodes. The graph
has no cycles: at most one inspection pass and one follow-up search.
"""

from __future__ import annotations

from typing import Any, TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from . import variants
from .config import Settings
from .ranking import rank_with_certificates
from .schemas import Paper, ProviderStatus, QueryPlan


class SearchState(TypedDict, total=False):
    query: str
    limit: int
    variant: str
    session: httpx.AsyncClient
    llm: Any
    budgets: Any
    fulltext_cache: dict | None
    plan: QueryPlan
    planner_work: tuple[int, int]
    retrieved: tuple[list[Paper], list[ProviderStatus], dict, list[str]]
    snapshot: Any
    papers: list[Paper]
    ranked: list[Paper]


def build_search_graph(settings: Settings):
    async def plan_node(state: SearchState) -> dict[str, Any]:
        plan, calls, tokens = await variants.plan_stage(
            settings, state["llm"], state["query"], state["session"]
        )
        return {"plan": plan, "planner_work": (calls, tokens)}

    async def retrieve_node(state: SearchState) -> dict[str, Any]:
        return {
            "retrieved": await variants.retrieve_stage(settings, state["plan"], state["session"])
        }

    async def certify_node(state: SearchState) -> dict[str, Any]:
        papers, providers, raw, warnings = state["retrieved"]
        warning, calls, tokens = await variants.verify_stage(
            state["llm"],
            state["plan"],
            papers[: settings.abstract_verify_top_n],
            state["session"],
        )
        planner_calls, planner_tokens = state["planner_work"]
        snapshot = variants.SearchSnapshot(
            plan=state["plan"],
            papers=papers,
            providers=providers,
            raw_provider_payloads=raw,
            warnings=[*warnings, *([warning] if warning else [])],
            planner_calls=planner_calls,
            planner_tokens=planner_tokens,
            abstract_calls=calls,
            abstract_tokens=tokens,
        )
        return {"snapshot": snapshot}

    async def inspect_node(state: SearchState) -> dict[str, Any]:
        # Work on a copy so the shared snapshot stays frozen across variants.
        papers = [paper.model_copy(deep=True) for paper in state["snapshot"].papers]
        await variants.inspect_stage(
            settings,
            state["llm"],
            state["snapshot"].plan,
            papers,
            state["variant"],
            state["session"],
            state["budgets"],
            state.get("fulltext_cache"),
        )
        return {"papers": papers}

    async def widen_node(state: SearchState) -> dict[str, Any]:
        papers = await variants.widen_stage(
            settings,
            state["llm"],
            state["snapshot"].plan,
            state["papers"],
            state["session"],
            state["budgets"],
        )
        return {"papers": papers}

    async def rank_node(state: SearchState) -> dict[str, Any]:
        papers = state.get("papers") or [
            paper.model_copy(deep=True) for paper in state["snapshot"].papers
        ]
        return {"ranked": rank_with_certificates(papers)[: state["limit"]]}

    def after_snapshot(state: SearchState) -> str:
        return "rank" if state["variant"] == "baseline_abs" else "inspect"

    def entry(state: SearchState) -> str:
        return after_snapshot(state) if state.get("snapshot") is not None else "plan"

    def after_inspect(state: SearchState) -> str:
        wider = state["variant"] == "refine" and settings.search_wider_enabled
        return "widen" if wider else "rank"

    graph = StateGraph(SearchState)
    graph.add_node("plan", plan_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("certify", certify_node)
    graph.add_node("inspect", inspect_node)
    graph.add_node("widen", widen_node)
    graph.add_node("rank", rank_node)
    graph.add_conditional_edges(START, entry, ["plan", "inspect", "rank"])
    graph.add_edge("plan", "retrieve")
    graph.add_edge("retrieve", "certify")
    graph.add_conditional_edges("certify", after_snapshot, ["inspect", "rank"])
    graph.add_conditional_edges("inspect", after_inspect, ["widen", "rank"])
    graph.add_edge("widen", "rank")
    graph.add_edge("rank", END)
    return graph.compile()
