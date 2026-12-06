import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "enrich_by_title_openalex.py"
_SPEC = importlib.util.spec_from_file_location("enrich_by_title_openalex", _SCRIPT)
enrichment = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(enrichment)


def test_exact_title_required_and_abstract_order_rebuilt() -> None:
    results = [
        {"id": "https://openalex.org/W1", "title": "Other paper", "abstract_inverted_index": {"Wrong": [0]}},
        {"id": "https://openalex.org/W2", "title": "A Paper: Method", "abstract_inverted_index": {"method": [2], "A": [0], "good": [1]}},
    ]
    assert enrichment.exact_abstract("A Paper - Method", results) == (
        "A good method", "https://openalex.org/W2"
    )
    assert enrichment.exact_abstract("Different title", results) is None
