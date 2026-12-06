import importlib.util
from pathlib import Path

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "collect_external.py"
_SPEC = importlib.util.spec_from_file_location("collect_external", _SCRIPT)
collect_external = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(collect_external)


def test_prepare_uses_frozen_keyword_query(tmp_path: Path) -> None:
    assert collect_external.prepare(tmp_path) == 0
    assert len(list(tmp_path.glob("*.txt"))) == 60
    natural = (tmp_path / "test-neg-01__scholar_A_natural.txt").read_text(encoding="utf-8")
    keyword = (tmp_path / "test-neg-01__scholar_B_keyword.txt").read_text(encoding="utf-8")
    assert "Papers since 2023 on retrieving scientific papers" in natural
    assert "scientific paper retrieval literature review unlabeled" in keyword


def test_parse_keeps_browser_provenance_and_exact_query(tmp_path: Path) -> None:
    path = tmp_path / "test-neg-01__scholar_B_keyword.txt"
    path.write_text(
        "timestamp_utc: 2026-11-30T04:00:00Z\n"
        "collected_by: agent_browser\n"
        "source_url: https://scholar.google.com/scholar?q=example\n"
        "A paper | https://example.org/paper | 2025\n",
        encoding="utf-8",
    )
    record = collect_external.parse_file(path)
    assert record is not None
    assert record["collected_by"] == "agent_browser"
    assert record["source_url"] == "https://scholar.google.com/scholar?q=example"
    assert record["exact_query_text"] == "scientific paper retrieval literature review unlabeled"
    assert len(record["top10"]) == 1
