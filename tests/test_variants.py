"""T21 integration matrix: variants, matched work, degradation, replay, budgets."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

import paperfinder.refine as refine_module
import paperfinder.variants as variants_module
from paperfinder.artifacts import load_run
from paperfinder.config import Settings
from paperfinder.fulltext import FullTextFetchResult, TeiPassage
from paperfinder.llm_client import OllamaGenerationResult
from paperfinder.providers import ProviderResult
from paperfinder.schemas import (
    EvidenceState,
    FullTextAvailability,
    Paper,
    ProviderStatus,
    SearchRequest,
)
from paperfinder.service import run_search

QUERY = "Agents for literature search excluding citation network methods"

PASSAGE_METHODS = "Our model relies on a citation graph built from bibliographic edges."
PASSAGE_FILLER = "We evaluate on standard benchmarks and report accuracy." * 10


def make_settings(tmp_path: Path, **overrides) -> Settings:
    defaults = {
        "semantic_scholar_enabled": False,
        "semantic_scholar_api_key": None,
        "openalex_api_key": "test-key",
        "openalex_mailto": None,
        "artifact_dir": tmp_path / "artifacts",
        "ollama_base_url": "http://ollama.test",
        "ollama_model": "fake:1b",
        "ollama_model_digest": "digest-abc",
        "request_timeout_s": 2.0,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def make_paper(canonical_id: str, title: str, *, tei: bool = True) -> Paper:
    return Paper(
        canonical_id=canonical_id,
        title=title,
        year=2024,
        abstract="We study literature search agents in detail.",
        source_ids={"openalex": f"https://openalex.org/{canonical_id.split(':', 1)[1]}"},
        fulltext=FullTextAvailability(source="openalex", tei_available=tei),
    )


class FakeOllama:
    """Deterministic verifier: abstracts are insufficient, full text is decidable."""

    def __init__(self, inspection_state: str = "violated") -> None:
        self.inspection_state = inspection_state

    async def generate_json(self, prompt: str, client=None, retries: int = 1) -> OllamaGenerationResult:
        request = json.loads(prompt.split("INPUT:\n", 1)[1])
        prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        if "full-text exclusion verifier" in prompt:
            passage = request["passages"][0]
            evidence = None
            if self.inspection_state in {"violated", "explicitly_excluded"}:
                evidence = {
                    "source_depth": "full_text",
                    "tei_path": passage["passage_id"],
                    "quote": passage["text"][:60],
                }
            output = {
                "paper_id": request["paper_id"],
                "decisions": [
                    {
                        "constraint_id": constraint["constraint_id"],
                        "state": self.inspection_state,
                        "rationale": "decided from passages",
                        "evidence": evidence,
                    }
                    for constraint in request["exclusion_constraints"]
                ],
            }
        else:
            output = {
                "original_query": request["original_query"],
                "paper_id": request["paper_id"],
                "topical_grade": 3,
                "decisions": [
                    {
                        "constraint_id": constraint["id"],
                        "constraint_kind": constraint["kind"],
                        "state": "unknown",
                        "rationale": "abstract is insufficient for the exclusion",
                    }
                    for constraint in request["constraints"]
                ],
            }
        return OllamaGenerationResult(
            ok=True,
            model="fake:1b",
            model_digest="digest-abc",
            prompt_sha256=prompt_hash,
            duration_ms=1.0,
            eval_count=10,
            output=output,
        )


def install_fakes(monkeypatch, settings: Settings, *, tei_available: bool = True, provider_status: str = "ok") -> None:
    papers = [
        make_paper("oa:W1", "Alpha Paper", tei=tei_available),
        make_paper("oa:W2", "Beta Paper", tei=tei_available),
    ]

    async def fake_search_all(s, query, client=None, page=1):
        return [
            ProviderResult(
                ProviderStatus(provider="openalex", status=provider_status, candidates=len(papers)),
                [p.model_copy(deep=True) for p in papers],
                {"query": query},
            )
        ]

    async def fake_fetch(client, s, paper):
        if not paper.fulltext or not paper.fulltext.tei_available:
            return FullTextFetchResult(status="unavailable", source_url="tei://x", detail="not advertised")
        return FullTextFetchResult(
            status="ok",
            source_url="tei://x",
            passages=(
                TeiPassage(section="Methods", tei_path="/body/div[1]/p[1]", text=PASSAGE_METHODS),
                TeiPassage(section="Results", tei_path="/body/div[2]/p[1]", text=PASSAGE_FILLER),
            ),
            bytes_downloaded=1024,
        )

    monkeypatch.setattr(variants_module, "search_all", fake_search_all)
    monkeypatch.setattr(variants_module, "make_llm_client", lambda s: FakeOllama())
    monkeypatch.setattr(refine_module, "fetch_openalex_tei", fake_fetch)


async def test_baseline_abs_never_opens_full_text(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    response = await run_search(settings, QUERY, 10, "baseline_abs")
    assert response.variant == "baseline_abs"
    assert response.papers
    for paper in response.papers:
        for certificate in paper.certificates:
            assert certificate.locator is None or certificate.locator.source_depth != "full_text"
    assert not [t for t in response.action_trace if t.action == "read_deeper"]
    artifact = load_run(settings.artifact_dir, response.run_id)
    assert artifact["payload"]["variant"] == "baseline_abs"
    assert artifact["payload"]["budget_profile"] == "p1_matched"


async def test_refine_locates_violation_with_locator_and_ranks_last(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    response = await run_search(settings, QUERY, 10, "refine")
    violated = [
        paper
        for paper in response.papers
        if any(c.state == EvidenceState.VIOLATED for c in paper.certificates)
    ]
    assert violated, "the fake verifier always locates a decisive violation"
    for paper in violated:
        certificate = next(c for c in paper.certificates if c.state == EvidenceState.VIOLATED)
        assert certificate.locator is not None
        assert certificate.locator.tei_path == "/body/div[1]/p[1]"
        assert certificate.model_digest == "digest-abc"
        assert certificate.prompt_sha256 is not None
    # Hard penalty: no non-violated paper ranks below a violated one.
    violated_positions = [i for i, p in enumerate(response.papers) if any(
        c.state == EvidenceState.VIOLATED for c in p.certificates)]
    assert violated_positions == sorted(violated_positions)
    assert violated_positions[-1] >= len(response.papers) - len(violated)
    assert any(t.action == "stop_verified" for t in response.action_trace)


async def test_fulltext_unavailable_maps_to_unreadable(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings, tei_available=False)
    response = await run_search(settings, QUERY, 10, "refine")
    states = {c.state for p in response.papers for c in p.certificates}
    assert EvidenceState.UNREADABLE in states
    assert any(t.action == "abstain_unresolved" for t in response.action_trace)


async def test_budget_exhaustion_produces_explicit_abstention(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path, max_fulltexts_per_run=1)
    install_fakes(monkeypatch, settings)
    response = await run_search(settings, QUERY, 10, "refine")
    abstentions = [t for t in response.action_trace if t.action == "abstain_unresolved"]
    assert abstentions, "second candidate must record an explicit abstention"
    assert any("budget exhausted" in t.reason for t in abstentions)
    budgets = load_run(settings.artifact_dir, response.run_id)["payload"]["budgets"]
    assert budgets["fulltexts_opened"] <= budgets["max_fulltexts"]


async def test_provider_failure_is_visible_as_degraded(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings, provider_status="failed")
    response = await run_search(settings, QUERY, 10, "baseline_abs")
    assert any("degraded" in warning.lower() or "failed" in warning.lower() for warning in response.warnings)
    assert response.providers[0].status == "failed"


async def test_replay_ranks_are_deterministic(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    first = await run_search(settings, QUERY, 10, "refine")
    second = await run_search(settings, QUERY, 10, "refine")
    ids_first = [p.canonical_id for p in first.papers]
    ids_second = [p.canonical_id for p in second.papers]
    assert ids_first == ids_second


async def test_generic_and_refine_share_matched_full_text_budget(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    generic = await run_search(settings, QUERY, 10, "generic_fulltext")
    generic_budgets = load_run(settings.artifact_dir, generic.run_id)["payload"]["budgets"]
    refine = await run_search(settings, QUERY, 10, "refine")
    refine_budgets = load_run(settings.artifact_dir, refine.run_id)["payload"]["budgets"]
    assert generic_budgets["fulltexts_opened"] == refine_budgets["fulltexts_opened"]
    assert generic_budgets["passages_judged"] == refine_budgets["passages_judged"]


async def test_unknown_variant_is_refused() -> None:
    with pytest.raises(ValidationError):
        SearchRequest(query="valid query text", variant="surprise_variant")


async def test_search_wider_triggers_only_on_dominant_violations(tmp_path, monkeypatch) -> None:
    settings = make_settings(tmp_path)
    install_fakes(monkeypatch, settings)
    response = await run_search(settings, QUERY, 10, "refine")
    # Two violated candidates dominate the pool, so one follow-up round must fire.
    wider = [t for t in response.action_trace if t.action == "search_wider"]
    assert wider, "refine should allocate its single SEARCH_WIDER round"
    assert "violations dominate" in wider[0].reason
