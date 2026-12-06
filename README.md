# Paper Finder Agent

An auditable scholarly-paper search service for the Cazoodle trial task. It searches Semantic Scholar and OpenAlex, uses a small local model to plan the query and check abstracts and open-access full text, and returns a typed evidence certificate for every paper and constraint.

## How it works

A LangGraph agent runs a bounded pipeline with no loops:

```
plan -> retrieve -> certify -> [inspect -> [widen]] -> rank
```

| Node | What it does |
|---|---|
| plan | The local model proposes year, venue, topic and exclusion constraints. A proposal is kept only if the words come from the request; any failure falls back to a regex parser. |
| retrieve | Deterministic sub-queries (exclusion clause removed) go to both providers; results are merged with reciprocal-rank fusion. Year, venue and survey-type checks are decided in code. |
| certify | The model judges the top abstracts. An asserted state needs an exact quote, otherwise it becomes `unknown`. |
| inspect | `generic_fulltext` and `refine` read open-access full text under identical caps. Only passage targeting differs: topic query versus the excluded concept (REFINE). |
| widen | `refine` only: one more result page when confirmed violations dominate. |
| rank | Confirmed violations go last. Unresolved states never earn a bonus. |

Missing evidence is never treated as proof that an exclusion is satisfied.

**Reliability warning.** On the development pairs, the local model failed the pre-registered reliability gate (see `artifacts/dev/DEVIATION_LOG.md`). Treat semantic certificates as suggestions to check, not as verified facts. Year and survey-type checks are rule-based.

## Setup (Windows, PowerShell)

Requirements: Python 3.11+, [uv](https://docs.astral.sh/uv/), [Ollama](https://ollama.com) and about 4 GB of free GPU memory.

```powershell
Copy-Item .env.example .env          # add OPENALEX_API_KEY and SEMANTIC_SCHOLAR_API_KEY
uv sync --extra dev
ollama pull qwen3.5:4b
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m uvicorn paperfinder.api:app --port 8000
```

In another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/v1/search -Method Post -ContentType 'application/json' -Body '{"query":"papers since 2022 on graph neural networks for paper ranking excluding citation-network edges","limit":5,"variant":"refine"}'
```

A search takes about one to three minutes on an RTX 4050 because the model runs one call at a time. Without `OPENALEX_API_KEY` no full text can be read. Without a Semantic Scholar key set `PAPERFINDER_S2_ENABLED=false`; do not mix those runs with two-provider runs.

## Demo page

With the API running, `.\.venv\Scripts\python.exe scripts\demo_ui.py` serves an interactive page at http://127.0.0.1:8001 with three tabs: (1) Asta, Google Scholar and the agent on one query, from the saved top-ten results, with buttons to open the real Google Scholar and to run the agent live on the same query; (2) the agent, live or from a saved run, with any variant; (3) a REFINE lab that runs the repository's own inspector twice (generic and REFINE passage targeting) on pasted text or on a real open-access paper chosen by title. Tabs 1 and 3 read saved files under `artifacts/v5/`; the agent code is untouched.

Hosted model for demos only: add `OPENROUTER_API_KEY=...` to `.env`, then run `.\scripts\start_demo.ps1` (it starts the API and the page with an OpenRouter model through process environment variables; the project default stays on the local model, and all reported results use the local model).

## Replay

Every run is saved under `artifacts/runs/` with its configuration, prompts hashes, provider payloads and action trace.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/v1/replay/RUN_ID
```

Replay returns the saved bytes and calls no external service.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check src tests
```

## Evaluation

Freeze the code first, then run the systems in the same time window.

```powershell
# 1. Agent arms from one shared snapshot per query
.\.venv\Scripts\python.exe scripts\run_matched.py --set primary o3

# 2. Asta and Google Scholar, by hand in a browser
.\.venv\Scripts\python.exe scripts\collect_external.py prepare
.\.venv\Scripts\python.exe scripts\collect_external.py import

# 3. Blinded pool and human labeling sheet
.\.venv\Scripts\python.exe scripts\canonicalize_pool.py
.\.venv\Scripts\python.exe scripts\build_labeling_sheet.py

# 4. Metrics from the exported human labels
.\.venv\Scripts\python.exe scripts\analyze_evaluation.py --labels path\to\human_labels.jsonl
```

The report's final results are in `artifacts/v5/full_20261203/` (labels merged from AI-drafted and human judgments, see the report for their review status). To recompute the external statistics from the saved metrics:

```powershell
.\.venv\Scripts\python.exe scripts\external_pairwise_stats.py --metrics artifacts\v5\full_20261203\evaluation_ai_draft\external_metrics.json --out external_pairwise_check.json
```

Planted-violator experiment (needs Ollama) and LitSearch retrieval anchor (needs API keys; `data/external/litsearch/queries.jsonl` is the query file):

```powershell
.\.venv\Scripts\python.exe scripts\planted_violator_experiment.py --out artifacts\v5\planted_rerun --seeds 5
.\.venv\Scripts\python.exe scripts\litsearch_anchor.py --queries data\external\litsearch\queries.jsonl --n 100 --seed 20261202 --out artifacts\v5\litsearch_rerun
```

Inspector on real labeled violators and the post-hoc attribution check (needs Ollama and `OPENALEX_API_KEY`):

```powershell
.\.venv\Scripts\python.exe scripts\inspect_labeled_violators.py --out artifacts\v5\real_violators_rerun
.\.venv\Scripts\python.exe scripts\attribution_gate_experiment.py --out artifacts\v5\attribution_gate_rerun
```

Verifier reliability:

```powershell
.\.venv\Scripts\python.exe scripts\benchmark_local_model.py --think off --run-name NEW_NAME
.\.venv\Scripts\python.exe scripts\analyze_benchmark.py artifacts\dev\benchmark\NEW_NAME
```

## Layout

- `src/paperfinder/` service and agent
- `prompts/` versioned prompts (hash-recorded in every run)
- `data/` queries, rubric, collections and labels
- `artifacts/` runs, benchmarks, evaluation output and the deviation log; `artifacts/v5/` holds results produced after the 2026-11-29 fixes
- `docs/reference/` plans, research package and evaluation protocol (the trial task PDF itself is not included)
