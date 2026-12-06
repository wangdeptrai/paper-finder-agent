"""The reliability report must expose unsupported raw assertions."""

import importlib.util
from pathlib import Path


def _benchmark_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "benchmark_local_model.py"
    spec = importlib.util.spec_from_file_location("benchmark_local_model", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_raw_invalid_quote_counts_against_locator_validity():
    module = _benchmark_module()
    rows = [
        {
            "json_valid": True, "constraint_kind": "positive", "deterministic": False,
            "human_state": "supported", "raw_text": '{"decisions":[{"state":"supported"}]}',
            "parsed": {"decisions": [{"state": "unknown"}]},
        },
        {
            "json_valid": True, "constraint_kind": "positive", "deterministic": False,
            "human_state": "supported", "raw_text": '{"decisions":[{"state":"supported"}]}',
            "parsed": {"decisions": [{"state": "supported", "evidence": {"quote": "exact"}}]},
        },
    ]
    report = module.summarize(rows, [1, 1], [], "model", "digest")
    assert report["asserted_locator_validity"] == 0.5
    assert report["semantic_state_accuracy"] == 0.5
