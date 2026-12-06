# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A scholarly-paper search agent (FastAPI + LangGraph, Python 3.11+, local Ollama model) plus the research evaluation built on it, for the Cazoodle trial task in `docs/reference/` (O1 compare Asta and Google Scholar, O2 build the service, O3 REFINE). The binding plan is `PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V5_RESEARCH_GROUNDED.md` with `evaluation_protocol_v1.md`, both in that folder; V3 still defines provider contracts, schemas and test discipline.

## Commands

Run from the repository root (PowerShell).

```powershell
uv sync --extra dev
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/test_variants.py::test_replay_ranks_are_deterministic -q
.\.venv\Scripts\python.exe -m ruff check src tests

# API server (needs Ollama running)
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m uvicorn paperfinder.api:app --reload --port 8000

# Evaluation, in order
.\.venv\Scripts\python.exe scripts\run_matched.py --set primary o3
.\.venv\Scripts\python.exe scripts\collect_external.py prepare   # human fills the files, then: import
.\.venv\Scripts\python.exe scripts\canonicalize_pool.py
.\.venv\Scripts\python.exe scripts\build_labeling_sheet.py       # human labels in the browser
.\.venv\Scripts\python.exe scripts\analyze_evaluation.py --labels <exported.jsonl>
```

- Call tools as `python -m ...`. Windows Application Control has blocked uv's console-script and editable-build launchers, hence `tool.uv.package = false`.
- `pytest` gets `src` on its path from `pyproject.toml`; most scripts insert it themselves, `validate_dev_labels.py`, `collect_dev_candidates.py` and `build_ai_annotation_input.py` need `PYTHONPATH=src`.
- Tests run offline with fake providers, model and TEI. `tests/test_variants.py` has the shared pattern (`make_settings`, `FakeOllama`, monkeypatching `variants.search_all`, `variants.make_llm_client` and `refine.fetch_openalex_tei`).
- Source and data files use CRLF line endings; `.gitattributes` disables conversion.

## Configuration

`Settings.from_env()` ([config.py](src/paperfinder/config.py)) loads the root `.env`; `.env.example` lists the common variables. Settings built directly (tests) default to `planner="regex"`, while `from_env` defaults to `llm`.

Model runs use the locally hosted `qwen3.5:4b` through Ollama. `PAPERFINDER_LLM_THINK` stays false: with thinking on the model spends the token limit on reasoning and returns an empty answer. The pipeline uses `num_predict=1536`; `benchmark_local_model.py` pins the frozen 768 itself. An OpenAI-compatible endpoint exists (`PAPERFINDER_LLM_API=openai` plus `PAPERFINDER_LLM_*`) and records its own model identity in certificates.

Full-text inspection requires `OPENALEX_API_KEY`. `PAPERFINDER_S2_ENABLED=false` gives the OpenAlex-only mode.

## Architecture

Request path: `api.py` → `service.run_search` → `variants.run_variant_search` → the LangGraph in [graph.py](src/paperfinder/graph.py) → `artifacts.save_run`. Graph nodes call the stage functions in [variants.py](src/paperfinder/variants.py) through the module, which is what lets tests monkeypatch them.

```
plan -> retrieve -> certify -> [inspect -> [widen]] -> rank
```

- `plan` (`planner.py`, `prompts/query_plan_v1.txt`): the model proposes constraints; they are kept only if grounded in the request, regex year constraints stay authoritative, and failures fall back to `query_plan.parse_query`. `topical_intent` is always the original query.
- `retrieve`: `retrieval_sub_queries` strips exclusion and year clauses before provider search; `ranking.fuse_ranks` (RRF, DOI/title dedup), priors, then deterministic metadata and survey-doctype certificates.
- `certify` (`verification.py`): the model sees only semantic constraints for the top N abstracts. Metadata and doctype certificates are never overwritten by the model.
- The state after `certify` is a `SearchSnapshot`. A run given a snapshot starts at `inspect`/`rank`, on a copy. `scripts/run_matched.py` uses this so all variants share one retrieval and one set of abstract judgments.
- `inspect` (`fulltext.py` → `passages.py` → `refine.py`): `generic_fulltext` and `refine` differ only in the passage query (stripped topic versus excluded concept). Unreadable candidates cost nothing and do not use an inspection slot.
- `widen`: `refine` only, one next-page search when two or more violations are confirmed; disabled in matched runs.

`BudgetTracker` covers the inspection stage only; planner and abstract calls are recorded separately in the saved budgets. Each run artifact stores `configuration` (model, digest, think, prompt hashes) and `decisive_exclusions`, which includes violators ranked below the returned list.

### Evidence invariants

These define the experiment, so preserve them when changing verification or ranking:

- A missing keyword never proves an exclusion is satisfied. `NO_VIOLATION_FOUND`, `UNKNOWN` and `UNREADABLE` are unresolved: no locator, no ranking bonus.
- Asserted states from the model need an exact quote from the supplied abstract or passage (`evidence.py`), at the matching source depth; otherwise they become `UNKNOWN`. The TEI source URL is bound server-side.
- Allowed states depend on polarity: positive/metadata use `supported`/`contradicted`; exclusions use `violated`/`explicitly_excluded`/`no_violation_found`.
- Missing metadata is `UNKNOWN`, never `CONTRADICTED`; a venue mismatch is also `UNKNOWN`.
- Provider or model failures stay visible and never abort the run or fabricate results.
- `generic_fulltext` and `refine` must keep identical budget caps.

## Research data and honesty rules

- `data/queries/`, `data/annotations/rubric.md` and the frozen prompts are SHA-256 locked in `artifacts/dev/*manifest.json` (raw bytes, CRLF). A prompt change means a new versioned file and a deviation entry.
- Any change to the benchmark, run configuration or metric code gets a dated entry in [DEVIATION_LOG.md](artifacts/dev/DEVIATION_LOG.md).
- `artifacts/runs/`, `artifacts/evaluation/` and `data/annotations/` hold the superseded pilot. Its metrics were affected by a pooling bug (see the log); new results go under `artifacts/v5/`. Several old scripts (`annotate_*.py`, `remap_labels.py`, `freeze_test_queries.py`, `collect_dev_candidates.py`) overwrite pilot or frozen files; do not run them casually.
- Do not tune on test queries; use `data/queries/dev_queries.jsonl`. Four test queries (`test-simple-01`, `test-neg-01`, `test-neg-03`, `test-comp-02`) were already used for tuning and must be reported separately.
- Pilot labels are AI-generated. Never present model labels as human labels, never automate Google Scholar or bypass a CAPTCHA, and report missing cells as missing.
- The local verifier failed the reliability gate: do not report semantic verification as reliable.
