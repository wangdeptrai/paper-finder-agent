# Stage 2 — Small-Step Execution Backlog

> Version: 1.0
> Date: 2026-11-24
> Scope: executable next steps after the P0 baseline, OpenAlex TEI layer, and Qwen runner smoke test
> Source plan: `..\PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V5_RESEARCH_GROUNDED.md`

## 0. Current checkpoint

Already complete:

- FastAPI service and thin LangGraph flow: `plan → retrieve → certify`.
- OpenAlex retrieval, optional Semantic Scholar adapter, RRF fusion, replay artifacts.
- Explicit OpenAlex-only fallback: `PAPERFINDER_S2_ENABLED=false`.
- OpenAlex `has_content`/`content_urls` handling.
- TEI XML download and deterministic XPath passage locators.
- Ollama installation and `qwen3.5:4b` download.
- JSON smoke test for Qwen3.5.
- Tests: 9 passing; Ruff clean.

Known environment facts:

- Python runtime used by the project: CPython 3.12.13 through `uv` (the project requires >=3.11).
- GPU: RTX 4050 Laptop, approximately 6 GB VRAM.
- OpenAlex key is configured locally and must never be committed.
- Semantic Scholar is currently disabled because the key is pending; this is a declared fallback, not a hidden substitution.

## 1. Execution rules

1. Complete tasks in ID order unless a dependency explicitly permits parallel work.
2. Every task must end with a test, artifact, or documented human decision.
3. Do not add a new provider, model, UI, vector database, or benchmark before the P0 gate for the current milestone passes.
4. Do not claim semantic or exclusion satisfaction without a validated evidence locator.
5. Do not mix OpenAlex-only and multi-provider runs in one result table; record provider scope in every run.
6. A task requiring human labels cannot be marked complete from model output alone.
7. If a gate fails, narrow the scope and record the reason instead of silently weakening the protocol.

## 2. Milestone map

| Milestone | Goal | Tasks | Exit condition |
|---|---|---|---|
| M1 | Freeze dev data and annotation contract | T01–T06 | 40–60 labeled dev pairs or explicit capacity fallback |
| M2 | Make local LLM evidence-safe | T07–T11 | model chosen or semantic verifier narrowed/NO-GO |
| M3 | Implement matched O3 variants | T12–T17 | B4/B5/R0 run on identical snapshots and budgets |
| M4 | Integrate and validate service | T18–T21 | end-to-end search returns auditable certificates |
| M5 | Freeze research evaluation | T22–T26 | frozen external/O3 run manifest ready |

---

## M1 — Development data and annotation contract

### T01 [P0] Correct the implementation status record

**Purpose:** remove stale environment claims before any benchmark.

**Actions:**

- Update `docs/IMPLEMENTATION_STATUS.md` to say that OpenAlex key and Ollama/Qwen are available.
- Record the actual Qwen digest from `/api/tags`.
- Record the current provider mode (`PAPERFINDER_S2_ENABLED=false`).

**Files:** `docs/IMPLEMENTATION_STATUS.md`.

**Verification:** `Get-Content docs/IMPLEMENTATION_STATUS.md`; no contradictory “key not configured” statement remains.

### T02 [P0] Define annotation schemas

**Purpose:** make the human reliability gate machine-readable before collecting labels.

**Actions:**

- Add `data/queries/dev_queries.jsonl` schema: `query_id`, `query`, category, topical intent, constraints, source, frozen hash.
- Add `data/annotations/dev_pairs.jsonl` schema: query ID, paper ID, constraint ID, evidence text, topical label, state label, annotator ID, adjudication status.
- Add Pydantic models and validators in `src/paperfinder/annotations.py`.
- Reject unknown state labels and evidence assertions without a locator.

**Acceptance:** invalid enum, missing query ID, and unsupported “satisfied by absence” records fail validation.

**Tests:** `tests/test_annotations.py`.

### T03 [P0, HUMAN] Freeze 10–12 development queries

**Purpose:** create a development set independent of final O3 test queries.

**Target mix:** simple semantic, metadata, compositional, negative/exclusion, and one navigational category.

**Human input required:** at least several real researcher information needs or an explicit declaration that the set is synthetic.

**Actions:**

- Write query text and hard constraints before inspecting model output.
- Remove near duplicates.
- Hash and freeze the file.

**Acceptance:** no query has ambiguous exclusion polarity; no final-test query appears in dev.

### T04 [P0] Collect OpenAlex dev candidate pools

**Purpose:** produce real papers and full-text availability records without using the local model.

**Actions:**

- Run OpenAlex-only retrieval for every dev query.
- Save raw responses and canonical candidate records.
- Keep top 20 initial candidates per query.
- Record `has_content`, TEI/PDF availability, DOI, OpenAlex ID, and abstract.

**Files/artifacts:** `artifacts/runs/`, `artifacts/dev_candidates/`.

**Acceptance:** every candidate has a stable ID; every provider error is retained in the artifact.

### T05 [P0, HUMAN] Build the 40–60-pair reliability sample

**Purpose:** prevent model selection based only on JSON validity.

**Stratify by:** metadata, positive semantic, exclusion, direct violation, explicit exclusion, unresolved/unreadable.

**Actions:**

- Select 40–60 paper×constraint pairs from T04.
- Two human annotators independently label the required state and evidence locator.
- Adjudicate disagreements.
- Measure annotation time per item.

**Acceptance:** pair labels are blind to model predictions and include a valid source span for any asserted semantic state.

### T06 [P0] Freeze the reliability manifest

**Purpose:** make the model benchmark replayable.

**Actions:**

- Hash query file, candidate file, annotation file, rubric, and prompt template.
- Write `artifacts/dev/reliability_manifest.json`.
- Record annotator count, adjudication policy, and missingness.

**Gate G2:** if human capacity is insufficient, switch to the declared 15-primary/6-O3 fallback and narrow automated claims.

---

## M2 — Local LLM and evidence-safe certificates

### T07 [P0] Implement Ollama client

**Purpose:** provide one bounded, cached, structured-output client.

**Actions:**

- Add `src/paperfinder/llm_client.py`.
- Use `/api/generate`, `stream=false`, `format=json`, bounded `num_ctx`, `num_predict`, and temperature 0.
- Record model name, digest, prompt hash, duration, prompt/eval counts, and raw response hash.
- Retry transport failures only; never retry malformed evidence as if it were correct.

**Acceptance:** client returns a typed result or a visible degraded error; no hidden fallback to a different model.

**Tests:** mocked HTTP success, timeout, malformed JSON, and model-unavailable cases.

### T08 [P0] Add evidence quote validator

**Purpose:** ensure model citations point to the actual source.

**Actions:**

- Validate that `quote` is an exact substring of the supplied abstract or TEI passage.
- Validate locator source depth and URL.
- Downgrade invalid quotes to `UNKNOWN`.
- Store normalized and original quote forms separately.

**Acceptance:** a model cannot emit `VIOLATED`, `SUPPORTED`, or `EXPLICITLY_EXCLUDED` without valid evidence or deterministic metadata.

### T09 [P0] Implement abstract relevance/constraint prompt

**Purpose:** create B4-ABS input/output without full-text decisions.

**Actions:**

- Add versioned prompt templates under `prompts/`.
- Ask for topical grade 0–3 separately from each constraint state.
- Require rationale, quote, and confidence only as descriptive fields; do not treat confidence as calibration.
- Preserve original query and constraint text in every prompt record.

**Tests:** prompt fixture, schema validation, quote validation, polarity cases.

### T10 [P0] Benchmark `qwen3.5:4b`

**Purpose:** establish primary candidate metrics.

**Actions:**

- Run the exact T06 manifest.
- Measure JSON validity, state accuracy, violation precision/recall, UNKNOWN rate, locator validity, latency, VRAM, and tokens.
- Cache all outputs.

**Acceptance:** results are tied to model digest and manifest hash; no cherry-picked pairs.

### T11 [P0-gated] Benchmark the comparator or record the gate decision

**Purpose:** compare against `qwen3:4b-instruct-2507-q4_K_M` only if it is affordable and stable.

**Actions:**

- Download/load the comparator one model at a time.
- Repeat T10 exactly.
- Select a model using semantic reliability first, then latency/cost.

**Fallback:** if comparator download/time is too costly, document a single-model gate and do not claim model comparison.

**Gate G6:** if semantic verification is unreliable, restrict confirmatory O3 to deterministic metadata and human-audited exclusion cases.

---

## M3 — B4/B5/REFINE implementation

### T12 [P0] Implement passage retrieval

**Purpose:** retrieve evidence from TEI deterministically before asking the model.

**Actions:**

- Add section-aware lexical matching over TEI passages.
- Prioritize Methods, Data, Experiments, Appendix, and Limitations sections.
- Add passage cap, character cap, and token estimate.
- Return stable passage IDs and locators.

**Tests:** exact match, case/punctuation normalization, section priority, empty corpus.

### T13 [P0] Implement B4-ABS control

**Purpose:** create the no-extra-reading baseline.

**Actions:**

- Initial retrieval → abstract/metadata certificates → rank.
- No full-text fetch and no follow-up search.
- Persist candidate and judgment counts.

**Acceptance:** B4 cannot make a full-text claim.

### T14 [P0] Implement B5-GENERIC control

**Purpose:** match full-text work without REFINE targeting.

**Actions:**

- Read the same number of OA full texts as R0.
- Use generic top passages under the same passage/token/model-call caps.
- Produce the same certificate schema.

**Acceptance:** initial candidate snapshot and actual budgets are shared with R0.

### T15 [P0] Implement REFINE disqualifier generation

**Purpose:** create exclusion-specific inspection queries.

**Actions:**

- Canonical disqualifier query = normalized forbidden predicate.
- Optional second query = domain-preserving synonyms only.
- Persist query text and source constraint ID.
- Reject expansions that introduce a new positive or negative predicate.

**Tests:** polarity preservation, no new constraint, maximum two queries.

### T16 [P0] Implement R0 refutation-first inspection

**Purpose:** find evidence that a top candidate violates an exclusion.

**Actions:**

- Trigger only for topically useful candidates with unresolved exclusions and remaining budget.
- Retrieve bounded disqualifier passages.
- Ask Qwen for `VIOLATED`, `EXPLICITLY_EXCLUDED`, or `UNKNOWN`.
- Validate quote and locator.
- Stop candidate inspection after a decisive valid violation or budget exhaustion.

**Acceptance:** absence of a matching passage maps to UNKNOWN, never satisfaction.

### T17 [P0] Implement matched-work trace

**Purpose:** make B5 versus R0 scientifically fair.

**Actions:**

- Share initial candidate artifact, candidate cap, full-text cap, passage cap, model calls, tokens, and wall-clock budget.
- Record exposure mismatch when OA full text is unavailable.
- Add action trace: `READ_DEEPER`, `SEARCH_WIDER`, `STOP_VERIFIED`, `ABSTAIN_UNRESOLVED`.

**Gate G8:** B4/B5/R0 produce auditable runs from identical initial snapshots and no unsupported state.

---

## M4 — Service integration and verification

### T18 [P0] Extend response certificates

**Purpose:** expose full-text evidence and action trace through the API.

**Actions:**

- Add `inspection_query`, `prompt_hash`, `model_digest`, locator fields, and action trace to response schemas.
- Keep backward compatibility for baseline artifacts.
- Add degraded warnings for missing OA full text and unavailable local model.

### T19 [P0] Add explicit run variants

**Purpose:** prevent accidental comparison contamination.

**Actions:**

- Add `variant` and `budget_profile` to every run artifact.
- Accept `baseline_abs`, `generic_fulltext`, and `refine` only through an explicit config.
- Refuse unknown variant names.

### T20 [P0] Add local-model inventory and smoke endpoint

**Purpose:** make environment state observable without downloading models.

**Endpoint:** `GET /v1/system/local-model`.

**Acceptance:** reports runner availability, configured model, installed models, and error detail without exposing secrets.

### T21 [P0] Integration test matrix

Run all of the following:

- OpenAlex-only baseline.
- Provider failure with degraded status.
- Full-text unavailable → `UNREADABLE/UNKNOWN`.
- Invalid quote → `UNKNOWN`.
- Valid violation → `VIOLATED` with locator.
- Replay returns the same deterministic ranked IDs.
- Budget exhaustion → explicit abstention.

**Commands:**

```powershell
cd D:\demo_v2\paper-finder
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m pytest -q
uv run ruff check src tests
```

---

## M5 — Research freeze and evaluation preparation

### T22 [P0, HUMAN] Freeze 20 primary and 8 O3 queries

- Use the distribution in `docs/evaluation_protocol_v1.md`.
- Freeze query text, constraints, category, and expert known-item targets before final runs.
- Use 15/6 fallback only with a recorded capacity decision.

### T23 [P0] Pre-register run configuration

Hash and save:

- query files;
- prompt files;
- model digest;
- provider mode;
- retrieval variant;
- budgets and thresholds;
- metric code version;
- annotation rubric.

### T24 [P0] Collect external Asta/Scholar pilot expansion

- Add 5–8 queries, including at least three exclusions.
- Record timestamp, locale, exact text, top results, errors, and screenshots/traces.
- Confirm whether the REFINE gap persists in live Asta.

### T25 [P0] Build blind candidate pool

- Union top-10 external/local candidates for primary evaluation.
- Union top-5 B4/B5/R0 candidates for O3.
- Deduplicate conservatively.
- Hide source and rank from annotators.

### T26 [P0] Prepare analysis skeleton without results

Create scripts/tables for:

- nDCG@10, P@5, QuerySuccess@5, MRR;
- FalseAccept@5, ViolationRecall@5, LocatorPrecision, UsefulVerified@5;
- UNKNOWN, abstention, calls, full texts, tokens, credits, latency;
- paired differences, exact sign test, bootstrap intervals, missingness bounds.

No result cell may be filled until the frozen runs and labels exist.

---

## 3. What can be automated versus what requires the user

### I can execute directly

- T01–T02, T04, T06, T07–T21, T23, T25–T26.
- API/client integration, schemas, tests, replay, benchmark scripts, and report scaffolding.

### User/human input is required

- T03: real information needs and final query intent.
- T05: independent human labels and adjudication.
- T22: final test query freeze and researcher known-item targets.
- Any decision to override a failed reliability or capacity gate.

If human labels are unavailable, the system can still be implemented, but the final report must narrow O3 claims and label the automated verifier as inconclusive.

## 4. Immediate next task

Start with **T01 → T02**:

1. Correct the status artifact.
2. Add annotation Pydantic models and validation tests.
3. Stop and report the gate before collecting/labeling development candidates.

This keeps each turn reviewable and prevents model implementation from outrunning the evaluation contract.

