"""Regression tests for the evidence, dedup, planner and matched-work fixes."""

from __future__ import annotations

import hashlib
import json

import httpx

import paperfinder.variants as variants_module
from paperfinder.artifacts import load_run
from paperfinder.config import Settings
from paperfinder.llm_client import OllamaClient, OllamaGenerationResult, OpenAICompatClient
from paperfinder.net import redact
from paperfinder.planner import PlannerOutput, merge_plan, plan_query
from paperfinder.query_plan import parse_query
from paperfinder.ranking import fuse_ranks
from paperfinder.schemas import EvidenceState, Paper
from paperfinder.service import run_search
from paperfinder.variants import SearchSnapshot, run_variant_search
from paperfinder.verification import (
    AbstractVerificationResponse,
    abstract_request_from,
    apply_abstract_certificates,
    apply_metadata_certificates,
    sanitize_b4_abs_response,
)
from tests.test_variants import QUERY, install_fakes, make_settings

SURVEY_QUERY = "RAG for scientific question answering since 2023, excluding surveys"


def _states(paper: Paper) -> dict[str, EvidenceState]:
    return {c.constraint_id: c.state for c in paper.certificates}


def test_survey_violation_survives_the_abstract_stage() -> None:
    plan = parse_query(SURVEY_QUERY)
    paper = Paper(canonical_id="oa:W1", title="A Survey of RAG", year=2024)
    apply_metadata_certificates(plan, [paper])
    apply_abstract_certificates(paper, plan, None, model_digest=None, failure_reason="down")
    assert _states(paper)["exclude_1"] == EvidenceState.VIOLATED
    assert _states(paper)["year_after"] == EvidenceState.SUPPORTED


def test_missing_year_is_unknown_not_contradicted() -> None:
    plan = parse_query(SURVEY_QUERY)
    paper = Paper(canonical_id="oa:W1", title="A method")
    apply_metadata_certificates(plan, [paper])
    assert _states(paper)["year_after"] == EvidenceState.UNKNOWN


def test_model_cannot_assert_a_state_through_a_metadata_locator() -> None:
    plan = parse_query("literature search excluding citation graphs")
    paper = Paper(canonical_id="oa:W1", title="T", abstract="We search papers.", url="u://1")
    request = abstract_request_from(plan, paper)
    response = AbstractVerificationResponse.model_validate(
        {
            "original_query": request.original_query,
            "paper_id": paper.canonical_id,
            "topical_grade": 3,
            "decisions": [
                {
                    "constraint_id": "exclude_1",
                    "constraint_kind": "exclusion",
                    "state": "violated",
                    "rationale": "made up",
                    "evidence": {
                        "source_depth": "metadata",
                        "source_url": "u://1",
                        "quote": "text that is nowhere in the paper",
                    },
                }
            ],
        }
    )
    cleaned = sanitize_b4_abs_response(response, request)
    assert cleaned.decisions[0].state == EvidenceState.UNKNOWN


def test_dedup_merges_preprint_and_missing_doi_but_not_conflicting_dois() -> None:
    published = Paper(canonical_id="oa:A", title="Same Work", year=2024, doi="10.1/pub",
                      source_ranks={"openalex": 1})
    no_doi = Paper(canonical_id="s2:B", title="Same work.", year=2024,
                   source_ranks={"semantic_scholar": 2})
    preprint = Paper(canonical_id="oa:C", title="Same Work", year=2023,
                     doi="https://doi.org/10.48550/arxiv.1", source_ranks={"openalex": 3})
    assert len(fuse_ranks([[published], [no_doi], [preprint]])) == 1
    other = Paper(canonical_id="oa:D", title="Same Work", year=2024, doi="10.2/other",
                  source_ranks={"openalex": 4})
    assert len(fuse_ranks([[published], [other]])) == 2


def test_planner_keeps_only_grounded_constraints() -> None:
    query = "Papers from NeurIPS 2024 on benchmark contamination without human annotation"
    plan = merge_plan(
        query,
        PlannerOutput(
            year_exact=2024,
            venue="NeurIPS",
            must_have=["benchmark contamination", "quantum chemistry"],
            must_not=["without human annotation", "reinforcement learning"],
        ),
    )
    predicates = {c.id: c.normalized_predicate for c in plan.constraints}
    assert predicates == {
        "year_exact": "year == 2024",
        "venue": "venue == NeurIPS",
        "exclude_1": "NOT uses(human annotation)",
        "positive_1": "about(benchmark contamination)",
    }
    assert plan.topical_intent == query


def test_planner_cannot_invent_an_exclusion_or_year() -> None:
    plan = merge_plan(
        "graph neural networks for ranking",
        PlannerOutput(year_from=2020, must_not=["graph neural networks"]),
    )
    assert plan.constraints == []


async def test_planner_failure_falls_back_to_regex() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"response": "not json"})

    settings = Settings.from_env()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        plan, work = await plan_query(OllamaClient(settings), SURVEY_QUERY, http_client=client)
    assert plan.parse_status == "regex_fallback"
    assert {c.id for c in plan.constraints} == {"year_after", "exclude_1"}
    assert work.model_calls == 1


async def test_ollama_request_disables_thinking(tmp_path) -> None:
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.read()))
        return httpx.Response(200, json={"response": "{}"})

    settings = make_settings(tmp_path)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await OllamaClient(settings).generate_json("p", client=client)
    assert seen["think"] is False


def test_gateway_client_never_claims_the_local_digest(tmp_path) -> None:
    settings = make_settings(tmp_path, llm_api="openai", llm_model="remote-model")
    assert OpenAICompatClient(settings).certificate_digest == "openai-compat:remote-model"


def test_redaction_removes_api_keys() -> None:
    assert redact("https://x.org/w?search=a&api_key=SECRET123") == (
        "https://x.org/w?search=a&api_key=***"
    )


async def test_variants_share_one_frozen_snapshot(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path, search_wider_enabled=False)
    install_fakes(monkeypatch, settings)
    baseline = await run_search(settings, QUERY, 10, "baseline_abs")
    stored = load_run(settings.artifact_dir, baseline.run_id)["payload"]
    first = await run_variant_search(settings, QUERY, 10, "baseline_abs")
    snapshot = SearchSnapshot(plan=first.plan, papers=first.papers, providers=first.providers)
    before = snapshot.model_dump_json()

    async def no_retrieval(*args, **kwargs):
        raise AssertionError("a snapshot run must not retrieve again")

    monkeypatch.setattr(variants_module, "search_all", no_retrieval)
    generic = await run_variant_search(settings, QUERY, 10, "generic_fulltext", snapshot=snapshot)
    refine = await run_variant_search(settings, QUERY, 10, "refine", snapshot=snapshot)
    assert snapshot.model_dump_json() == before
    assert generic.snapshot_id == refine.snapshot_id
    assert generic.budgets["fulltexts_opened"] == refine.budgets["fulltexts_opened"] > 0
    assert "configuration" in stored


async def test_abstract_stage_does_not_consume_the_inspection_budget(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path, max_inspection_calls_per_run=1)
    install_fakes(monkeypatch, settings)
    outcome = await run_variant_search(settings, QUERY, 10, "generic_fulltext")
    assert outcome.budgets["abstract_model_calls"] == 2
    assert outcome.budgets["model_calls"] == 1
    assert outcome.budgets["fulltexts_opened"] == 1


async def test_abstract_certificates_record_the_prompt_hash(tmp_path, monkeypatch) -> None:
    class Failing:
        async def generate_json(self, prompt: str, client=None, retries: int = 1):
            return OllamaGenerationResult(
                ok=False,
                model="m",
                model_digest="digest-x",
                prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
                duration_ms=1.0,
                error_code="transport_error",
            )

    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    monkeypatch.setattr(variants_module, "make_llm_client", lambda s: Failing())
    outcome = await run_variant_search(settings, QUERY, 10, "baseline_abs")
    certificate = outcome.papers[0].certificates[0]
    assert certificate.state == EvidenceState.UNKNOWN
    assert certificate.prompt_sha256 and certificate.model_digest == "digest-x"
    assert any("unverified" in warning for warning in outcome.warnings)
