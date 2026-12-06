from paperfinder.api import app
from paperfinder.artifacts import load_run, save_run
from paperfinder.config import Settings
from paperfinder.fulltext import openalex_tei_url, openalex_work_id, tei_to_passages
from paperfinder.graph import build_search_graph
from paperfinder.local_model import LocalModelStatus
from paperfinder.query_plan import parse_query
from paperfinder.ranking import fuse_ranks
from paperfinder.schemas import FullTextAvailability, Paper


def test_parser_preserves_original_and_detects_exclusion() -> None:
    query = "Papers since 2022 on GNNs excluding citation-network edges"
    plan = parse_query(query)
    assert plan.original_query == query
    assert any(c.id == "year_after" and c.deterministic for c in plan.constraints)
    assert any(c.id == "exclude_1" for c in plan.constraints)


def test_fusion_deduplicates_by_doi_and_merges_provenance() -> None:
    left = Paper(canonical_id="s2:a", title="Same Paper", doi="10.1/x", source_ids={"semantic_scholar": "a"}, source_ranks={"semantic_scholar": 1})
    right = Paper(
        canonical_id="oa:b",
        title="Same paper!",
        doi="https://doi.org/10.1/x",
        source_ids={"openalex": "b"},
        source_ranks={"openalex": 2},
        fulltext=FullTextAvailability(source="openalex", tei_available=True),
    )
    fused = fuse_ranks([[left], [right]])
    assert len(fused) == 1
    assert fused[0].source_ids == {"semantic_scholar": "a", "openalex": "b"}
    assert fused[0].fulltext is not None and fused[0].fulltext.tei_available
    assert fused[0].rrf_score > 0


def test_saved_response_is_replayable_with_real_run_id(tmp_path) -> None:
    run_id = save_run(tmp_path, {"response": {"run_id": "pending", "replay_url": "pending"}})
    artifact = load_run(tmp_path, run_id)
    assert artifact is not None
    assert artifact["payload"]["response"]["run_id"] == run_id
    assert artifact["payload"]["response"]["replay_url"].endswith(run_id)


def test_graph_has_expected_topology() -> None:
    graph = build_search_graph(Settings.from_env())
    mermaid = graph.get_graph().draw_mermaid()
    assert "plan" in mermaid
    assert "retrieve" in mermaid
    assert "certify" in mermaid


def test_semantic_scholar_can_be_disabled_for_openalex_only_fallback(monkeypatch) -> None:
    monkeypatch.setenv("PAPERFINDER_S2_ENABLED", "false")
    assert Settings.from_env().semantic_scholar_enabled is False


def test_tei_parser_returns_stable_paths_and_section_names() -> None:
    xml = b'''<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><body>
      <div><head>Methods</head><p>We use a citation graph.</p></div>
      <div><head>Results</head><p>No citation edges are used in this ablation.</p></div>
    </body></text></TEI>'''
    passages = tei_to_passages(xml)
    assert [(p.section, p.text) for p in passages] == [
        ("Methods", "We use a citation graph."),
        ("Results", "No citation edges are used in this ablation."),
    ]
    assert all(passage.tei_path.startswith("/") for passage in passages)
    assert len({passage.tei_path for passage in passages}) == len(passages)


def test_openalex_tei_location_is_derived_from_provenance() -> None:
    paper = Paper(
        canonical_id="oa:W1",
        title="Example",
        source_ids={"openalex": "https://openalex.org/W1"},
    )
    assert openalex_work_id(paper) == "W1"
    assert openalex_tei_url("W1").endswith("/W1.grobid-xml")


def test_local_model_status_keeps_configured_model_when_unavailable() -> None:
    status = LocalModelStatus(available=False, configured_model="qwen3.5:4b", detail="connection refused")
    assert status.configured_model == "qwen3.5:4b"
    assert not status.installed_models


def test_local_model_inventory_endpoint_is_registered() -> None:
    paths = {route.path for route in app.routes}
    assert "/v1/system/local-model" in paths

