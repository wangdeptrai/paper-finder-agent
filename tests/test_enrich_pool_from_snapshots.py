import importlib.util
import json
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "enrich_pool_from_snapshots.py"
_SPEC = importlib.util.spec_from_file_location("enrich_pool_from_snapshots", _SCRIPT)
enrichment = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(enrichment)


def test_enriches_only_matching_query_and_title(tmp_path: Path) -> None:
    snapshots = tmp_path / "snapshots"
    snapshots.mkdir()
    (snapshots / "q1.json").write_text(json.dumps({"papers": [
        {"title": "A Paper: Method", "abstract": "Exact abstract."},
        {"title": "Another Paper", "abstract": "Other abstract."},
    ]}), encoding="utf-8")
    pool = [
        {"pair_id": "p1", "query_id": "q1", "title": "A Paper - Method", "abstract": None},
        {"pair_id": "p2", "query_id": "q2", "title": "A Paper - Method", "abstract": None},
        {"pair_id": "p3", "query_id": "q1", "title": "Another Paper", "abstract": "Original"},
    ]
    enriched, provenance = enrichment.enrich(pool, snapshots)
    assert enriched[0]["abstract"] == "Exact abstract."
    assert enriched[1]["abstract"] is None
    assert enriched[2]["abstract"] == "Original"
    assert provenance == [{"pair_id": "p1", "snapshot": "q1.json"}]


def test_merges_corpus_abstract_only_for_matching_identity() -> None:
    rows = [
        {"pair_id": "p1", "abstract": None},
        {"pair_id": "p2", "abstract": "Existing"},
    ]
    key = [
        {"pair_id": "p1", "canonical_id": "CorpusId:123"},
        {"pair_id": "p2", "canonical_id": "CorpusId:456"},
    ]
    result, provenance = enrichment.merge_corpus_abstracts(
        rows, key, {"123": "Fetched", "456": "Other"}
    )
    assert [row["abstract"] for row in result] == ["Fetched", "Existing"]
    assert provenance == [{"pair_id": "p1", "corpus_id": "123"}]
