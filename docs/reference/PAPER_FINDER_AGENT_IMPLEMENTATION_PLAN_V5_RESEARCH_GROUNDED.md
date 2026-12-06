# Paper Finder Agent — Implementation Plan V5 (Research-Grounded)

> Status: recommended execution specification
> Date: 2026-11-24
> Supersedes: V3 and V4 for novelty, live-Asta assumptions, O3 design, stack, evaluation, and schedule
> Preserves: V3 provider contracts, typed schemas, provenance, raw snapshots, replay, safety, and test discipline unless overridden here

## 1. Binding decisions

1. **Headline O3 is REFINE**, not EAAA: Refutation-First Inspection for Negative-Constraint Evidence.
2. EAAA becomes an internal engineering mechanism/baseline; it is not claimed as novel.
3. Generic evidence cards are not novel: live Asta already exposes per-paper criteria and evidence snippets.
4. Generic adaptive search is not novel: PaperScout, HALT, Table-as-Search, Adaptive-RAG, and AutoSearch establish the relevant prior art.
5. Paraphrase stability is a diagnostic only, not the headline feature.
6. Logical negative-query reranking and iterative fact verification are also prior art (NS-IR, E-SENS, FIRE); REFINE remains a paper-search-specific audit contract and matched evaluation.
7. Primary scope remains 20 external queries and 8 O3 queries, with explicit 15-query/6-O3 fallback if human capacity fails on Day 2.
8. Full-text inspection is top-candidate-only, OA-only, and resource matched. No paywall bypass.
9. Typed plain functions must run end-to-end before adding a thin LangGraph wrapper.
10. The report will use only observed results. No table may be pre-filled with invented metrics.

## 2. Product and research claim

### 2.1 Product capability

Given a natural-language research need, the service returns real, traceable papers with:

- topical relevance;
- deterministic metadata checks;
- paper × constraint states;
- exact evidence locations when a state is asserted;
- explicit unresolved constraints;
- a bounded action trace;
- provider/model/cost provenance.

For exclusions, REFINE actively attempts to find disqualifying full-text evidence. A missing hit never becomes “satisfied.”

### 2.2 Safe contribution wording

Use only if implemented and supported by final results:

> We implement and evaluate REFINE, a refutation-first inspection capability for exclusion-constrained scholarly search. For each top candidate and negative constraint, REFINE searches accessible full text for disqualifying evidence, returns an auditable located violation or explicit UNKNOWN, and allocates one bounded follow-up action to reading deeper or searching wider. We evaluate false acceptance under matched work against abstract-only and generic full-text controls.

Never use “first,” “solves negation,” “guarantees compliance,” “calibrated,” or “proves absence.”

## 3. Minimal architecture

```text
POST /v1/search
  -> preserve original query
  -> parse intent + metadata + positive + exclusion constraints
  -> retrieve S2 relevance + OpenAlex lexical
  -> optionally add OpenAlex rerank/semantic if Day-1 gates pass
  -> normalize + conservative dedup + RRF
  -> local Qwen topical grading
  -> deterministic metadata verification
  -> abstract evidence states
  -> REFINE trigger on top candidates with unresolved exclusions
       -> READ_DEEPER: fetch bounded OA TEI/PDF and search disqualifier passages
       -> or SEARCH_WIDER: one topic-preserving follow-up
  -> final rank + certificate + warnings + trace
```

Required endpoints:

- `POST /v1/search`
- `GET /health`
- `GET /v1/runs/{run_id}` for trace/replay inspection if schedule permits; otherwise persist artifacts and expose run ID in search response.

## 4. Domain model

### 4.1 Query plan

```python
class ConstraintKind(str, Enum):
    METADATA = "metadata"
    POSITIVE = "positive"
    EXCLUSION = "exclusion"

class Constraint(BaseModel):
    id: str
    kind: ConstraintKind
    text: str
    normalized_predicate: str
    deterministic: bool = False

class QueryPlan(BaseModel):
    original_query: str
    topical_intent: str
    constraints: list[Constraint]
```

### 4.2 Evidence certificate

```python
class EvidenceState(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    VIOLATED = "violated"
    EXPLICITLY_EXCLUDED = "explicitly_excluded"
    NO_VIOLATION_FOUND = "no_violation_found"
    UNKNOWN = "unknown"
    UNREADABLE = "unreadable"

class EvidenceLocator(BaseModel):
    source_depth: Literal["metadata", "abstract", "full_text"]
    source_url: str | None
    section: str | None
    page: int | None
    tei_path: str | None
    start_char: int | None
    end_char: int | None
    quote: str | None

class ConstraintCertificate(BaseModel):
    constraint_id: str
    state: EvidenceState
    locator: EvidenceLocator | None
    inspection_query: str | None
    rationale: str
    prompt_hash: str | None
    model_digest: str | None
```

Enforce:

- `VIOLATED`, `EXPLICITLY_EXCLUDED`, `SUPPORTED`, and `CONTRADICTED` require deterministic evidence or a valid locator.
- `NO_VIOLATION_FOUND` and `UNREADABLE` map to user-visible unresolved/UNKNOWN status.
- absence of a keyword cannot satisfy an exclusion.

### 4.3 Action trace

Actions are `STOP_VERIFIED`, `READ_DEEPER`, `SEARCH_WIDER`, and `ABSTAIN_UNRESOLVED`. Log reason features, candidate IDs, full-text availability, budgets, calls, tokens, costs, and resulting state changes.

## 5. Retrieval and OSS stack

### 5.1 P0 packages

- Python 3.11 managed by `uv`.
- FastAPI, Pydantic v2, Uvicorn.
- HTTPX async, Tenacity, `aiolimiter`.
- LangGraph only as a thin orchestration layer after plain functions pass.
- SQLite for indexes/metadata and filesystem JSON/JSONL for immutable raw/replay artifacts.
- `lxml`/BeautifulSoup for TEI; PyMuPDF only when TEI is unavailable and the OA PDF license permits access.
- `ranx` or `ir_measures` for ranking metrics; SciPy/statsmodels for paired analyses.

### 5.2 Provider variants to gate on development data

| ID | Retrieval stack | Role |
|---|---|---|
| R0 | Semantic Scholar relevance | sanity baseline |
| R1 | S2 + OpenAlex lexical + RRF | mandatory baseline |
| R2 | R1 + OpenAlex lexical `rerank=true` | Day-1 gated |
| R3 | R1 + OpenAlex semantic | Day-1 gated |
| R4 | S2 + OA lexical-rerank + OA semantic + RRF | select only if dev gain justifies calls |

OpenAlex semantic is limited to 50 results and one request/second and cannot be combined with lexical search in the same request. Treat each mode as a distinct source. Cache every response.

### 5.3 Full text

Use OpenAlex `has_content`/`content_urls` and fetch TEI XML for a bounded top set. The documented free allowance is sufficient for a small daily research batch but must be monitored. Use a `HEAD` check when useful. Fallback to legal OA links from Semantic Scholar. Never crawl publisher pages or bypass access controls.

### 5.4 Local models

Hardware gate: RTX 4050 Laptop GPU with 6,141 MiB VRAM.

Evaluate on 40–60 human-labeled dev paper×constraint pairs:

- primary candidate: `qwen3.5:4b` quantized;
- comparator: `qwen3:4b-instruct-2507-q4_K_M`;
- optional reranker after P0: Qwen3-Reranker-0.6B.

Choose one model on semantic reliability and latency, not JSON validity alone. Run one loaded model at a time with bounded context (start 4,096; raise only if measured). Cache outputs by query/paper/prompt/config/model digest.

## 6. REFINE algorithm

### 6.1 Trigger

Evaluate top `k_refine` candidates after abstract verification. Trigger only when:

- query has at least one exclusion;
- a candidate is topically grade-predicted ≥2;
- exclusion is unresolved or weakly supported;
- OA full text is available or the pool contains too many confirmed violations;
- budget remains.

### 6.2 Disqualifier construction

For each exclusion, create at most two domain-preserving disqualifier queries:

1. canonical forbidden method/property;
2. a compact synonym/implementation expansion generated from the query context.

The expansion cannot add a new exclusion. Store both queries and the parse that generated them.

### 6.3 Passage retrieval

- Split TEI by section and paragraph with stable paths.
- Retrieve a small passage set using lexical BM25/token matching plus optional local embedding only if it fits P0.
- Include method, data, experiment, appendix, and limitations sections preferentially.
- Cap passages, characters, and tokens identically across R0-REFINE and B5-GENERIC.

### 6.4 Verification

Ask the local model to classify the relationship between the passage and the exclusion, with a structured output and quoted span. Validate that the quote is an exact substring of the source. If quote validation fails, downgrade to UNKNOWN.

Prioritize any valid `VIOLATED` result. `EXPLICITLY_EXCLUDED` requires direct wording that the forbidden property is not used, not merely lack of mention.

### 6.5 Ranking

Ranking may:

- hard-penalize confirmed violations;
- preserve topical score but label unresolved candidates;
- promote candidates with supported positives and no confirmed violation;
- never promote `NO_VIOLATION_FOUND` as if it were verified satisfaction.

Freeze weights on development data. Report both ranking and state-quality metrics so a relevance gain cannot hide verification errors.

## 7. Experimental variants

| ID | Description | Final role |
|---|---|---|
| B0 | S2 only | dev diagnostic |
| B1 | selected multi-source retrieval | dev diagnostic |
| B2 | B1 + local topical grade | dev diagnostic |
| B4-ABS | metadata + abstract evidence; no extra action | O3 control |
| B5-GENERIC | generic matched-budget full-text inspection | O3 targeting control |
| R0-REFINE | disqualifier-targeted full-text inspection | O3 treatment + external agent |
| H0-HALT | evidence-coverage stop on same snapshot | nearest-prior diagnostic |
| E0-ESENS | trap-query penalty | optional nearest-negative-retrieval diagnostic |

B5 and R0 must share the initial pool and receive equal actual work: provider calls, full texts successfully read, passages exposed, papers judged, LLM calls, token ceilings, and wall-clock budget. If full-text availability creates mismatch, report it and run a matched-availability subset.

## 8. Evaluation

Follow `docs/evaluation_protocol_v1.md`. Key decisions:

- 10–12 dev, 20 primary test, 8 O3 exclusion-heavy queries.
- Two Google Scholar arms; never merge them.
- Same-day/±2h collection, randomized system order, five sentinel queries.
- Blind canonical records; do not judge system snippets.
- Separate topical relevance from constraint states.
- Two annotators for all O3 and 25% stratified main pool.
- Primary REFINE metrics: FalseAccept@5, ViolationRecall@5, LocatorPrecision, UsefulVerified@5, UNKNOWN rate, and matched cost.
- Exact paired tests and paired bootstrap; N=8 remains exploratory.

## 9. Reproducibility and safety

Persist:

- raw HTTP response bytes and redacted request signature;
- query, plan, candidates, dedup mapping, ranks, certificates, actions;
- code SHA, dependency lock, config/prompt hashes, model tag/digest;
- timestamps, provider versions where known, credits/calls/tokens/latency;
- annotation export, adjudication, metrics, and analysis version;
- replay fixtures that produce deterministic ranked IDs for deterministic stages.

Fallbacks:

- provider unavailable: run remaining source with degraded flag;
- all sources unavailable without replay: HTTP 503;
- full text unavailable: UNKNOWN/UNREADABLE, never scrape or hallucinate;
- local model unavailable: source-only ranking with degraded flag;
- verifier fails reliability gate: narrow O3 or report NO-GO;
- never fabricate papers or evidence.

## 10. Repository target

```text
paper-finder/
  pyproject.toml
  uv.lock
  README.md
  .env.example
  src/paperfinder/
    api.py
    config.py
    schemas.py
    providers/{base,semantic_scholar,openalex}.py
    retrieval/{normalize,dedup,fusion}.py
    fulltext/{openalex_tei,passages}.py
    llm/{client,prompts,parser,verifier}.py
    refine/{trigger,disqualifier,inspect,rank}.py
    graph.py
    replay.py
  tests/
  configs/
  prompts/
  data/{queries,qrels}/
  artifacts/{raw,runs,replay,annotations,figures}/
  docs/
  report/
```

## 11. Fifteen-day critical path

### Days 1–2 — gates and freeze draft

- Initialize Git and Python 3.11 `uv` project.
- Install/test Ollama or approved local runner; benchmark both 4B models.
- Smoke S2 and OpenAlex lexical/rerank/semantic/full-text contracts.
- Complete 5–8 Asta/Scholar pilots, including at least three exclusions.
- Freeze query taxonomy, annotation rubric, failure handling, and capacity estimate.
- Create the 40–60-pair verifier reliability set.

**Gate G2:** if expected annotation capacity is insufficient, switch to 15 primary/6 O3; if full-text access is too sparse, restrict O3 domains/queries to OA-rich fields before freeze.

### Days 3–4 — deterministic baseline

- HTTP client, rate limits, retries, raw snapshots, cache, replay.
- Provider adapters, normalization, dedup, RRF.
- Source-only `/v1/search` and `/health` as plain functions.

**Gate G4:** B0/B1 run end-to-end and replay exact deterministic IDs.

### Days 5–6 — LLM and certificates

- Query parser, topical grader, metadata rules, abstract verifier.
- Evidence quote exact-match validation.
- Run human reliability gate and select/narrow model.
- Add thin LangGraph only after plain pipeline works.

**Gate G6:** no unsupported assertion can escape without a locator; verifier decision recorded.

### Days 7–8 — REFINE and controls

- OA TEI fetch/parser and stable passage locators.
- Disqualifier construction, refutation inspection, B5 generic control.
- H0 diagnostic; E0 only if P0 is stable.
- Match actual work and freeze thresholds/prompts/configs.

**Gate G8:** B4/B5/R0 share snapshots, enforce budgets, and produce auditable traces.

### Days 1–10 — live external collection in parallel

- Collect Asta and Scholar outcomes under frozen arms.
- Run R0 in the same window and preserve snapshots.

### Days 9–12 — pool and annotate

- Canonicalize, blind, label topical relevance and constraints.
- Double-label O3 and 25% main pool; adjudicate.
- Track items/hour and missingness.

### Day 13 — analysis and final novelty audit

- External metrics, causal O3 comparisons, exact/paired statistics, costs.
- Error taxonomy: parsing, retrieval, full-text coverage, passage retrieval, verifier, ranking.
- Recheck the novelty claim against observed Asta and closest prior art; narrow if needed.

### Days 14–15 — deliverables

- Six-page report plus references.
- Clean install/replay verification and release manifest.
- Five-minute video with real service/replay trace and real measured figures.

## 12. Effort budget

Target 105–125 hours for the full 15-day scope:

- research/pilot/freeze: 12–16h;
- deterministic service: 20–24h;
- LLM/certificates: 16–20h;
- REFINE/full text/controls: 18–24h;
- collection/pooling/annotation: 22–30h;
- analysis/report/video/release: 17–22h.

This is aggressive. Drop E0, UI, extra APIs, and optional rerankers before reducing evaluation integrity.

## 13. Six-page report allocation

| Section | Pages |
|---|---:|
| Problem, research questions, contributions | 0.5 |
| O1 protocol + Asta/Scholar findings | 1.0 |
| SOTA + exact novelty boundary | 0.75 |
| O2 design/implementation/reproducibility | 1.25 |
| O3 REFINE + controls | 1.0 |
| Results, cost, reliability, errors | 1.25 |
| Limitations, AI use, conclusion | 0.25 |

References are outside the six pages. Results remain `PENDING` until measured.

## 14. Demo storyboard (5 minutes)

- 0:00–0:35 — task and key O1 observation.
- 0:35–1:15 — architecture and public/open-source stack.
- 1:15–2:25 — live/replay search on a normal query.
- 2:25–3:40 — exclusion query: generic output versus REFINE located violation/UNKNOWN.
- 3:40–4:35 — external comparison, O3 paired result, and resource cost.
- 4:35–5:00 — limitations, null-result honesty, reproducibility, AI-use disclosure.

## 15. Acceptance criteria

The research submission is complete only when:

- live Asta/Scholar observations exist for frozen queries or explicit failure records;
- the service runs end-to-end and returns only real, traceable papers;
- REFINE is implemented, not merely described;
- every asserted semantic/exclusion state has valid evidence or is UNKNOWN;
- B4/B5/R0 are compared under actual matched work;
- human labels cover evaluated ranks with agreement/missingness reported;
- external and O3 metrics are computed from frozen artifacts;
- claims match the final prior-art/Asta audit even if results are null;
- clean install/replay, ≤6-page report, and five-minute demo are verified.

## 16. Immediate next actions

1. Initialize the project repository and `uv` Python 3.11 environment.
2. Install/smoke the local model runner and download only the two gated 4B candidates.
3. Acquire API keys through the user’s normal secure process; never commit them.
4. Implement provider/replay P0 before the agent framework.
5. Expand live Asta/Scholar pilot to 5–8 queries and validate that the REFINE product gap persists.

