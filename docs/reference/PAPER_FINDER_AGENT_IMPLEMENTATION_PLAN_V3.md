# Paper Finder Agent — Research-Grounded Engineering Execution Plan V3

> **Status:** SPECIFICATION / IMPLEMENTATION NOT STARTED  
> **Created:** 2026-11-23  
> **Audience:** coding agent, research engineer, human evaluator  
> **Language:** Vietnamese (technical artifacts, schemas, API fields in English)  
> **Source of truth:** `Trial Task - AI Product Research & Research Engineer - 2026-11-22(1).pdf`, `deep-research-report.md`, `PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN.md` (V1), `deep-research-report_v2.md` (audit).  
> **Project name:** `paper-finder-agent`  
> **Deadline:** 10–15 days from the assigned start; deadline date must be confirmed by submitter.  
> **Hardware:** one local RTX 4050, exact VRAM and system RAM **unknown until measured**. No concurrent GPU model serving.  
> **Policy:** zero fabricated citations, papers, benchmark results, or evidence; do not automate Google Scholar scraping.

---

## 0. READ THIS FIRST — binding instructions to the coding agent

**Objective:** deliver all Cazoodle criteria: **O1** observe/compare live Ai2 Asta Find Papers vs Google Scholar and survey SOTA; **O2** build/test a reproducible, running scholarly-paper search service using LLM + agentic framework + public scholarly APIs; **O3** implement **and evaluate** an innovation beyond baseline Paper Finder. Deliver **≤6-page report excluding references**, reproducible source/README, and **5-minute demo video**.

**This is a work contract, not a green light to fabricate research.** Implementation may be automated. Human actions (Asta/Scholar observation, independent relevance judgments, recorded video) are *blocked until evidence is supplied*. If human data are missing, emit an explicit pending checklist; do not simulate them or label them complete.

### 0.1 Non-negotiable engineering rules

1. **Preserve research framing.** Reference Asta public pipeline/AstaBench, LitSearch, SPECTER2/SciRepEval, BRIGHT, Stage-Aware Decomposition, CoveR, E-SENS, MultiConIR/ExcluIR, Adaptive-RAG and AutoSearch (see §15). Do not claim components already present in prior literature are novel.
2. **No Asta fork as implementation.** Read official Asta OSS for architecture and evaluation insights; build an independent agent; keep distinctions: *observed production* ≠ *public frozen OSS snapshot* ≠ *paper descriptions*.
3. **One GPU model:** default `qwen3:4b-q4_K_M` via Ollama; use it **sequentially** for parsing, grading, and evidence checks. GPU model size, VRAM, throughput and structured-output accuracy must pass Day-1/Day-5 gates; otherwise degrade, not bluff.
4. **Hosted retrieval, not hosted LLM:** S2 + OpenAlex lexical mandatory; OpenAlex semantic **P0 conditional** on verified key/credits/smoke test. No GPU-resident embedding or cross-encoder. arXiv optional, only with measured coverage need.
5. **Keep full original query** in initial retrieval. Decompose constraints **for later reranking/verification**, as suggested by Stage-Aware Query Decomposition. Additional queries must preserve positive semantic context.
6. **Guard against non-reproducibility:** raw API HTTP response snapshots, code SHA, config hash, prompts hash, Ollama model digest, provider versions, query IDs, timestamp and candidate lists. Offline replay must produce identical ranked outputs for deterministic stages and persisted LLM judgments.
7. **Never treat raw LLM confidence as calibrated probability.** Default method is **EAAA** (Evidence-Aware Adaptive Acquisition); use “CEAA/calibrated” only if calibration is explicitly evaluated on held-out development data. SAT/VIOL/UNK are evidence states, not calibrated predictive probabilities.
8. **No unsupported evidence.** `satisfied` requires a metadata check or a valid source span plus judged entailment; literal substring match alone validates *provenance*, **not truth of the inference**. If uncertain, choose `unknown` and expose this status.
9. **Ablation fairness:** share the same frozen initial candidates / initial LLM judgments across applicable variants; use replay and paired runs. Compare adaptive/generic actions under **actual** provider API calls, novel papers judged, LLM tokens, and provider credits; compare *quality–cost frontier*, not only max request caps.
10. **No test-set tuning**. Freeze dev/test query IDs, grading rubric, scorer, prompts and weights before final test judgments. Any change after freeze requires a versioned protocol deviation in `docs/deviations.md`.
11. **Preserve runnable baseline.** Service must work in B0/B1 mode even when Ollama/OpenAlex semantic unavailable. Any fallback must be visible via `warnings/degraded_components`.
12. **Prioritize evidence over extras.** If time short, remove optional arXiv, Crossref, BGE, UI, SPECTER2/FAISS/Qdrant, citation expansion; **never** silently remove O1 or O3 evaluation.

### 0.2 Priority and completion convention

- `P0`: required for submission and rigorous primary evaluation.
- `P0-gated`: required only when an explicitly defined smoke test succeeds; otherwise recorded fallback is acceptable.
- `P1`: optional extension; implement only after P0 reaches `GO`.
- `HUMAN`: requires actual human observation, judgment or sign-off.
- `DONE`: code exists, tests pass, immutable artifact/proof committed; mere code-writing is not enough.
- For each task record `status`, `owner`, `dependencies`, `commit`, `test_command`, `test_result`, `evidence_path`, `blocker` in `docs/progress.md`.

---

## 1. Audit verdict and decisions versus V1 + V2 critique

**Assessment: the V2 critique is largely correct.** It accurately flags a feasibility blocker (44-query annotation) and scientific blocker (ECCL overlap with existing literature). It correctly improves OpenAlex semantic search handling and insists on model-judge reliability and *actual* resource-matched controls. **However, V2's CEAA itself overlaps prior adaptive/cost-aware retrieval**: [Adaptive-RAG (NAACL 2024)](https://aclanthology.org/2024.naacl-long.389/), [AutoSearch (Findings ACL 2026)](https://aclanthology.org/2026.findings-acl.1399/), [CRAG (2024)](https://arxiv.org/abs/2401.15884), and budget-aware active RAG research. Therefore the novelty claim must remain **scoped and empirical**, not a claim to invent adaptive retrieval or expected utility.

| Audit claim | Verdict | Final engineering decision |
|---|---|---|
| 44 queries × 3 systems + per-constraint matrix too large | **Agree** | **30 frozen primary queries**, 10–12 separate dev; fine-grained annotation only on preselected **12 O3 queries**. If workload high, explicitly report missingness rather than guessing. |
| Asta OSS differs from production | **Agree / official README confirms** | Use three evidence layers; compare live UI directly and manually. |
| ECCL novelty weak | **Agree** | Replace main O3 policy with **EAAA**, retain ECCL *verification/gap representation* as engineering mechanism, not novelty claim. |
| CEAA/EAAA is automatically novel | **Disagree** | Add Adaptive-RAG, AutoSearch, CRAG and budget-aware active retrieval to closest prior art; state bounded *scholarly-paper-specific evidence-aware policy* as **hypothesis requiring evaluation**. |
| OpenAlex semantic allows no metadata filters | **Incorrect in V1** | Only one of `search`, `search.exact`, `search.semantic` per request; supported metadata `filter=` parameters can accompany `search.semantic`. Verify exact whitelist before use. |
| OpenAlex semantic should be P0 | **Agree with gate** | Day-1 smoke + key/quota/credit check; P0 when usable; documented B1-only fallback otherwise. |
| Qwen4B structured JSON implies reliable judge | **Disagree** | Distinguish schema validity from semantic accuracy; human-reviewed development gate; fall back to `unknown`. |
| Need exact resource matching | **Agree** | B6 has a *shared-trigger resource-matched* control plus a fixed-budget sensitivity test; log actual work. |
| Cross-encoder/BM25/arXiv deserve P0 | **Disagree** | No GPU cross-encoder, BM25 optional pool feature, arXiv P1; use RRF and Qwen. |
| AstaBench should be checked early | **Agree** | Validation smoke Day 2, secondary only; don't replace live Asta/Scholar comparison. |
| Many endpoints/UI are P0 | **Disagree** | Only `/v1/search` and `/health` required; OpenAPI docs free from FastAPI. |

**Scientific research statement, if supported:** “We investigate a bounded evidence-aware paper-acquisition policy that uses per-paper, per-constraint verified/violated/unknown states and observable tool cost to decide whether and where to allocate an additional scholarly-search round.” Never write “first adaptive retriever”, “first coverage-aware”, “novel negation method”, or “calibrated” without evidence.

### 1.1 Acceptance of proposed novelty

EAAA is a **system-level candidate improvement** beyond ordinary search/rerank. It *may not* be demonstrably beyond Asta production until observing whether Asta already performs analogous evidence- and budget-sensitive acquisition. O3 is passed by **clear capability definition + real implementation + rigorous demonstration of outcome**, not by a catchy method name. If baseline Asta demonstrates an equivalent capability, narrow contribution to a measured, specific differentiator (e.g. per-constraint explanations and resource efficiency), and state the overlap.

---

## 2. Research → implementation traceability and chosen OSS

| Evidence | Practical lesson | Implementation decision | Boundary |
|---|---|---|---|
| [Asta Paper Finder official repo](https://github.com/allenai/asta-paper-finder), [AstaBench](https://github.com/allenai/asta-bench) | Manual-coded multi-stage workflow with LLM decision points and relevance judgments | ~6-node explicit LangGraph `StateGraph` (or plain functions if graph becomes a blocker) | Public snapshot ≠ live production |
| [LitSearch, EMNLP 2024](https://aclanthology.org/2024.emnlp-main.840/) | Realistic literature-search semantics matter | Categorized queries, retrieval + reranking, use LitSearch as SOTA evidence | LitSearch mainly ML/NLP |
| [SPECTER, ACL 2020](https://aclanthology.org/2020.acl-main.207/) and [SciRepEval/SPECTER2, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.338/) | Scientific embeddings improve representation/search | Hosted OpenAlex semantic candidate source to keep VRAM free; do **not** claim we use SPECTER2 | No local citation-embedding index |
| [BRIGHT, ICLR 2025](https://openreview.net/forum?id=ykuc5q381b) | Reasoning-intensive retrieval remains difficult | Hard compositional/negative and rare categories in benchmark | BRIGHT not a replacement for paper search benchmark |
| [Stage-Aware Query Decomposition, EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1644/) | Stage matters; preserve original-query semantic context | Use full query in initial candidate retrieval; extract constraints for verifier and follow-up | Avoid naive separate-subquery top-k union |
| [CoveR, SIGIR 2026](https://arxiv.org/abs/2605.28522), [MultiConIR, EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.726/) | Coverage and multi-condition retrieval already studied | Explicit per-paper hard-constraint matching | Verify that paper findings and quotations are faithful before final report |
| [ExcluIR, AAAI 2025](https://ojs.aaai.org/index.php/AAAI/article/view/33451), [E-SENS, GroundLM 2026](https://aclanthology.org/2026.groundlm-1.28/) | Negative constraints have prior art | Typed exclusion + deterministic violation penalties | `NOT` keyword filtering alone insufficient |
| [Adaptive-RAG 2024](https://aclanthology.org/2024.naacl-long.389/), [AutoSearch 2026](https://aclanthology.org/2026.findings-acl.1399/), [CRAG 2024](https://arxiv.org/abs/2401.15884) | Adaptive/budgeted retrieval is established | Compare adaptive vs fixed/generic under measured budget, treat EAAA as a narrower synthesis | No blanket novelty claim |
| [PaperQA2](https://arxiv.org/abs/2409.13740), [OpenScholar](https://github.com/AkariAsai/OpenScholar) | Strong evidence/provenance patterns | Reference-only; no full-text ingestion as P0 | Primarily QA/synthesis |

**Source audit note:** An unverified or broad placeholder reference is **not** an acceptable citation. Agent must resolve exact URL/DOI before writing final report; use `docs/research_evidence.md` to track verified and pending references. No stale repo-star counts needed.

### 2.1 Fixed tech stack

| Layer | Choose | Why | Priority |
|---|---|---|---|
| Language/runtime | Python 3.11, `uv` with `uv.lock` | Reproducible and manageable dependency graph | P0 |
| HTTP service | FastAPI + Uvicorn + Pydantic v2 | Typed API & OpenAPI docs | P0 |
| Agent orchestration | LangGraph `StateGraph` | Bounded conditional edges and explicit state | P0; thin graph |
| Single local LLM | Ollama + `qwen3:4b-q4_K_M` | 4B Q4 quantized tag exists; local GPU | P0-gated by stress and judge quality |
| Scholarly API 1 | Semantic Scholar Academic Graph | Broad relevance search + paper metadata | P0 |
| Scholarly API 2 | OpenAlex lexical (`search`) | Complementary candidate source and metadata | P0 |
| Hosted semantic source | OpenAlex (`search.semantic`) | Semantic candidate generation with no local model | P0-gated Day 1 |
| Fusion | Reciprocal Rank Fusion (`k=60`) | No cross-provider score calibration needed | P0 |
| Rerank | Same Qwen4B; typed relevance output | Single GPU model | P0-gated judge quality |
| Verification | Deterministic metadata + Qwen evidence judgment | Per-constraint states with provenance | P0 |
| EAAA acquisition | Deterministic policy from verified/unknown/violated matrix | Reproducible decision and ablatable algorithm | P0 |
| Cache/trace | SQLite + raw JSON/JSONL, SHA256 digests | Replay and source provenance | P0 |
| Unit/integration tests | pytest, pytest-asyncio, HTTPX MockTransport/respx, Ruff | Fast offline tests | P0 |
| Metrics | `ir-measures`, NumPy, pandas, SciPy | Standard IR metrics + paired bootstrap | P0 |
| Optional experiments | BGE-reranker-v2-m3 on CPU, AstaBench validation | Diagnose Qwen bottleneck, secondary benchmark | P1 |
| Excluded | Qdrant, FAISS full-corpus, Pyserini, ColBERTv2 serving, STORM, Haystack/LlamaIndex migration, LiteLLM | High cost/dependency load for small API-retrieved pool | Not P0 |

### 2.2 Model/provider contract verification before coding

- **Ollama** structured outputs use `format=<JSON Schema>` in chat API; measure JSON validity with actual Qwen model, not just server feature: [official guide](https://docs.ollama.com/capabilities/structured-outputs). Pin exact model digest (use `ollama show`/`ollama list`) and GPU VRAM as observed by `nvidia-smi` and `ollama ps`.
- **OpenAlex** docs: [semantic search](https://help.openalex.org/api/semantic-search/), [auth/quotas](https://help.openalex.org/api/authentication/), [pricing](https://help.openalex.org/access/pricing/). Only **one search mode** per call, but semantic mode **supports an allowlist of filters**. Currently 1 semantic request/sec is documented. Pricing/credits must be read at runtime and logged, not hardcoded as a permanent guarantee.
- **Semantic Scholar** Academic Graph tutorial: [official tutorial](https://www.semanticscholar.org/product/api/tutorial). API key initial **1 request/s across endpoints** subject to authorization and current account policy. Do not confuse `/paper/search` relevance with `/paper/search/bulk` (different ranking/pagination).
- **arXiv** ([API user manual](https://info.arxiv.org/help/api/user-manual.html)): P1 recency fallback only if incremental coverage is measured.

---

## 3. Architecture V3: explicit six-node, single-GPU pipeline

```text
POST /v1/search (FastAPI)
    |
    v
[1 parse] ----------------------------> (conservative QuerySpec if Qwen unavailable)
    |
    v
[2 retrieve] -- async HTTP with per-provider rate limits --> S2 + OA lexical + OA semantic[gated]
    |
    v
[3 fuse] -- canonical IDs / conservative dedup / source rank / RRF / deterministic metadata
    |
    v
[4 judge] -- Qwen relevance + per-constraint evidence on short list
    |             |
    |             +-- Evidence matrix SAT / VIOL / UNK, uncertain when unsupported
    v
[5 acquire?] -- deterministic evidence-aware utility + actual remaining budget
    |                          |
  STOP                      ONE ROUND ONLY
    |                          |
    |              <=2 topic-preserving gap/contrastive queries
    |                          |
    |                extra provider retrieval, dedup
    |                only new papers judged with Qwen
    |                score and matrix recomputed
    |                          |
    +--------------------------+
    v
[6 finalize] -- rank, abstention transparency, evidence provenance, trace
    |
    v
SearchResponse: actual papers + DOI/IDs + verified evidence + warnings
```

**Graph design:** nodes are `parse`, `retrieve`, `fuse`, `judge`, `acquire`, `finalize`. The `acquire` node may execute exactly one bounded follow-up internally, or split conditional subgraph if necessary; no open-ended ReAct. `StateGraph` state holds typed `QuerySpec`, source lists, canonical candidates, cached judgments, action logs, counters, phase and errors. Avoid looping if `round>=1`.

### 3.1 First-stage retrieval strategies

- **B0**: S2 `/graph/v1/paper/search` relevance list for *original full query*.
- **B1**: B0 + OpenAlex lexical `search=<original query or carefully normalized equivalent>` → RRF.
- **B2**: B1 + OpenAlex semantic `search.semantic=<original query>`; metadata filters only if expressible and verified. Must not append OpenAlex `search` and `search.semantic` in the same call.
- **B3+**: Same B2 candidate snapshot with Qwen relevance scoring; use Qwen context-efficient input (title + 1 short abstract, bounded 2–3 papers/call).
- **B4+**: Add SAT/VIOL/UNK verification and constraint-aware final rank.
- **B5**: Add evidence-aware adaptive acquisition; one extra round if utility exceeds threshold.
- **B6**: Generic follow-up control on the **same B5 trigger set** and matched actual work; no evidence-targeted selection.
- **B7**: Ablate unknown/abstention handling while preserving original candidate/judgment budget; show what is lost. **Never** relabel unknown as verified in any user-facing results; implement B7 only as offline scoring ablation.

### 3.2 Resource defaults (STARTING POINTS; change dev-only then freeze)

```yaml
service:
  top_k: 10
  request_timeout_s: 150
  max_concurrent_requests: 1
llm:
  provider: ollama
  model: qwen3:4b-q4_K_M
  base_url: http://127.0.0.1:11434
  temperature: 0
  num_ctx: 4096
  max_output_tokens: 512
  max_parallel_calls: 1
  invalid_json_retries: 1
  max_calls_per_query: 12
retrieval:
  s2: {enabled: true, limit: 30, rps: 1}
  openalex_lexical: {enabled: true, limit: 30}
  openalex_semantic: {enabled: true, gate: true, limit: 20, rps: 1}
  arxiv: {enabled: false}
  rrf_k: 60
  max_unique_candidates: 80
  initial_judge_top_n: 12
  additional_judge_top_n: 8
  cache_ttl_hours: 24
  timeout_s: 20
policy:
  method: eaaa
  max_extra_rounds: 1
  max_extra_queries: 2
  max_extra_provider_calls: 4
  min_verified_full_matches: 5
  utility_threshold: 0.0
  use_uncalibrated_discrete_unknown: true
  cost_unit: actual_provider_calls_and_llm_judgments
experiment:
  replay: false
  freeze_config: true
```

Do not interpret settings as validated optimum. If semantic unavailable, log `openalex_semantic_disabled` and run B1/B3 variants without mislabeling them as B2. If local 4B judge fails, run deterministic-only search and mark semantic verification O3 **not validated**; human intervention may be needed rather than claiming a pass.

### 3.3 Execution budget and cost accounting

- Keep a per-request counter **before and after every operation**: `provider_requests_by_source`, `http_status`, `new_unique_papers`, `papers_sent_to_llm`, `LLM_calls`, `input_tokens`, `output_tokens`, `elapsed_ms`, `openalex_credits_if_reported`, `cache_hits`, `fallbacks`.
- Account for retries in *actual* provider calls, separate from logical search requests. Cached calls cost zero network requests but have a marked `replay/cache_hit` flag; never compare cached B5 to live B6 and call latency fair.
- For benchmark **quality** use frozen candidate snapshots and stored judgments; for **live cost/latency** run separate, fully logged cold/warm scenarios. Avoid stale snapshot / current-paper drift.
- `max_llm_calls_per_query` includes parse, relevance, evidence and follow-up generation; enforce hard budget. On exhaustion return `unknown` and preserve actual retrieved results.

---

## 4. Typed data contracts (Pydantic v2; create before workflow)

Implement models with `extra='forbid'` for LLM JSON, immutable original query, explicit enums, and Python `Field(default_factory=list)` to avoid mutable defaults.

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Constraint(StrictModel):
    id: str
    polarity: Literal["positive", "negative", "metadata"]
    field: Literal["topic", "method", "task", "dataset", "evaluation", "domain", "year", "author", "venue", "other"]
    operator: Literal["contains", "excludes", "gte", "lte", "equals", "preference"]
    value: str | int
    importance: Literal["hard", "soft"] = "hard"
    weight: float = Field(default=1.0, ge=0, le=1)

class QuerySpec(StrictModel):
    original_query: str
    intent: Literal["semantic", "navigational", "metadata", "mixed"]
    constraints: list[Constraint] = Field(default_factory=list)
    modifiers: list[str] = Field(default_factory=list)
    parse_status: Literal["llm", "fallback"] = "llm"

class Paper(StrictModel):
    canonical_id: str
    title: str
    abstract: str | None = None
    year: int | None = None
    doi: str | None = None
    s2_paper_id: str | None = None
    s2_corpus_id: str | None = None
    openalex_id: str | None = None
    arxiv_id: str | None = None
    authors: list[str] = Field(default_factory=list)
    venue: str | None = None
    urls: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    metadata_conflicts: list[str] = Field(default_factory=list)

class Evidence(StrictModel):
    source_field: Literal["title", "abstract", "metadata", "snippet"]
    exact_text: str | None = None
    source_record_sha256: str
    verified_span: bool = False

class Judgment(StrictModel):
    paper_id: str
    constraint_id: str
    status: Literal["satisfied", "violated", "unknown"]
    evidence: Evidence | None = None
    provenance_checked: bool = False
    verifier_model: str | None = None

class AcquisitionDecision(StrictModel):
    action: Literal["stop", "acquire"]
    selected_constraint_id: str | None = None
    reason_code: Literal["enough_verified", "budget", "low_utility", "missing_evidence", "provider_unavailable", "acquire"]
    estimated_utility: float
    computed_features: dict[str, float] = Field(default_factory=dict)

class SearchRequest(StrictModel):
    query: str = Field(min_length=3, max_length=1500)
    k: int = Field(default=10, ge=1, le=20)
    mode: Literal["default", "baseline", "full"] = "default"

class RankedPaper(StrictModel):
    paper: Paper
    rank: int
    relevance_grade: int | None = Field(default=None, ge=0, le=3)
    score: float
    judgments: list[Judgment] = Field(default_factory=list)
    evidence_status: Literal["verified", "partial", "unknown"]

class SearchResponse(StrictModel):
    query: str
    run_id: str
    mode: str
    papers: list[RankedPaper]
    warnings: list[str] = Field(default_factory=list)
    degraded_components: list[str] = Field(default_factory=list)
    query_spec: QuerySpec | None = None
    acquisition_decision: AcquisitionDecision | None = None
    trace_path: str | None = None
```

**Design fix:** `relevance_grade` is a **model-predicted proxy**, never human qrels. Store `human_relevance` separately in `eval/qrels.jsonl` (not mixed into user-facing `SearchResponse`). Never serialize local filesystem absolute paths to clients in production; `trace_path` is optional dev-only metadata. Stable deterministic ordering: final score desc, then canonical_id asc.

### 4.1 Canonicalization and provenance requirements

- DOI strip `https://doi.org/`, `doi:`, whitespace; lowercase DOI; normalize % escapes only if unambiguous; don't lose legitimate suffixes.
- OpenAlex IDs and S2 IDs are **source-scoped identifiers**, not interchangeable. Merge by explicit cross-provider DOI/known external IDs, then conservative title+year+first-author matching; title fuzzy match alone can cause false merges.
- Record alias list; preserve source metadata conflicts (year, title, DOI) instead of silently choosing wrong value. Prefer DOI/verified ID when available.
- arXiv version normalization only if arXiv is enabled; preprint and peer-reviewed versions may be related but not always identical.
- For OpenAlex abstract inverted index, reconstruct abstract preserving source text; avoid hallucinating missing abstracts; `null` remains missing.
- A missing abstract reduces ability to verify semantic claims; do **not** auto-mark conditions violated.

### 4.2 Example request/response (illustrative; all papers are placeholders)

```json
{"query":"papers after 2022 on RAG for scientific QA, excluding biomedical QA", "k":5, "mode":"full"}
```

```json
{
  "query":"papers after 2022 on RAG for scientific QA, excluding biomedical QA",
  "run_id":"example-not-a-real-run",
  "mode":"full",
  "papers":[],
  "warnings":["Illustrative response; no retrieval executed"],
  "degraded_components":[],
  "query_spec":null,
  "acquisition_decision":null,
  "trace_path":null
}
```

No fake DOI/title examples in tests unless explicitly prefixed `FIXTURE` or `EXAMPLE` and prevented from being shown as live retrieval.

---
## 5. Provider integration — exact adapter contract and reliability

### 5.1 Shared interface (implement `retrieval/base.py`)

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class ProviderQuery:
    text: str
    year_min: int | None = None
    year_max: int | None = None
    limit: int = 30
    mode: str = "relevance"

@dataclass
class ProviderResult:
    provider: str
    mode: str
    query: ProviderQuery
    papers: list[Paper]  # keep provider-native rank in separate metadata
    raw_snapshot_sha256: str
    actual_http_calls: int
    latency_ms: int
    api_credits: float | None
    warning: str | None
```

- An adapter receives provider query, returns **ordered** ranked papers, raw snapshot hash, response metadata and actual cost. Do not remove provider native rank before fusion.
- Use `httpx.AsyncClient` with per-provider limiter. Treat errors 429/5xx/timeouts with retry/backoff and `Retry-After`; no infinite retry; account for retries as actual work.
- Live mode writes HTTP response body to `artifacts/provider_snapshots/{run_id}/{source}_{mode}_{hash}.json` using atomic writes; **replay mode never accesses network** and reads fixed snapshots.
- Credentials from `.env` only. Never commit API keys; do not include them in prompts/traces/snapshots. Redact `api_key` in stored URLs and headers.

### 5.2 Semantic Scholar (`retrieval/s2.py`) — P0

- API base `https://api.semanticscholar.org/graph/v1`; relevance endpoint `GET /paper/search` with `query`, `limit`, and minimal `fields` requested (e.g., `paperId,corpusId,title,abstract,year,authors,externalIds,url,venue,citationCount`). **Validate field and response shapes with live smoke test** before freezing.
- Do not substitute `/paper/search/bulk` without updating baseline definition: bulk and relevance search have different semantics.
- `x-api-key` header if available; use conservative 1 rps across S2 endpoints; trace each 429 and service error.
- A candidate without abstract remains eligible but its content-level evidence should be UNKNOWN unless title contains an unequivocal claim.
- Tests: search response normalization, empty list, missing DOI, missing abstract, 429→backoff, malformed body, exhausted quota; verify no fake IDs.

### 5.3 OpenAlex lexical (`retrieval/openalex.py`) — P0

- API base `https://api.openalex.org/works`; lexical query via `search` **only** and metadata `filter` when allowed. Include API key per up-to-date docs.
- Parse nested work `ids`, DOI, `publication_year`, `authorships`, `primary_location` and `abstract_inverted_index`. Guard absent properties.
- Preserve `relevance_score` only as source metadata; do not compare absolute scores across providers.
- Exact natural-language original query is the primary input. If a deterministic normalization is applied, log both original and sent query. Do not use unseen LLM rewrites in primary baseline.

### 5.4 OpenAlex semantic (`retrieval/openalex.py`) — P0-gated

- Use `search.semantic=...` **instead of** `search=...`, never both in one request. It **can** be accompanied by supported `filter` parameters; verify allowlist and unsupported fields with official docs before building requests.
- Observe official documented semantic limits: **max input 2000 characters, max results 50, 1 request/sec** at time of writing; source [OpenAlex semantic search](https://help.openalex.org/api/semantic-search/). Clamp input safely only for the semantic query, while preserving full `QuerySpec.original_query` and noting truncation.
- Do not hardcode claim about current embedding backbone: OpenAlex developer/help pages may show different generation/updated descriptions; implementation only depends on documented API behavior. Record version and date checked.
- Day-1 smoke must demonstrate `200`, results IDs, filter supported, remaining credits/usage where exposed, and rate-limit recovery. If key/credits unavailable → disable semantic with **documented** fallback; B2/B3/B4/B5 names must then be annotated `no_semantic` and not be compared to semantic-enabled runs under same label.
- Optional `filter=publication_year:>2022` example is *only* for user-requested date restriction. Exclusion on content such as “not biomedical QA” must not be faked by an unsupported metadata filter.

### 5.5 arXiv and Crossref — P1 only

- Implement arXiv only if 3–5 dev cases show unique-relevant recent works unavailable from current S2/OpenAlex candidates. One connection and polite rate limiting per official manual; handle versions.
- Crossref only as DOI metadata resolver for specific ambiguous records if necessary. Not a P0 paper-relevance search engine.

### 5.6 Ranking & dedup (`normalize.py`, `fusion.py`)

Use RRF per **source list** (S2 relevance, OA lexical, OA semantic) and original source ranks; de-duplicate **before** counting unique candidates while preserving all source-rank occurrences for fusion.

\[
RRF(p)=\sum_{l\in L:\,p\in l}\frac{1}{60+rank_l(p)}
\]

- Expose RRF breakdown per candidate for trace and explanatory debugging.
- Local BM25 on a few dozen candidate abstracts is **pool reranking**, not a first-stage retrieval experiment. Mark it optional and keep outside B0/B1/B2 core comparison unless tested as a separate B2b.
- Citation counts, years, author names may differ across data sources; don't use hidden tie-breaking that biases recency or high-citation papers unless query explicitly asks.
- Candidate budgets: `max_unique_candidates=80`, judge shortlist 12 initially and ≤8 new after follow-up. Verify shortlist does not systematically exclude rare papers on dev. If it does, update dev-only before freeze.

---

## 6. Local Qwen model, prompts and evidence verification

### 6.1 Runtime and model smoke

```bash
nvidia-smi
ollama pull qwen3:4b-q4_K_M
ollama show qwen3:4b-q4_K_M
ollama ps
```

Required test: three representative queries with 1/3/5 constraints, 3 rounds each (9 queries), at `num_ctx=4096`, `temperature=0`, JSON schema output. Log peak VRAM, memory offload, token latency, schema-parse success and content-quality errors. Stop if OOM or throughput infeasible. Do not present these numbers as available until measured.

### 6.2 Typed prompts (stored as versioned files)

- `prompts/query_parse_v1.md`: original query → `QuerySpec` (intent, typed constraints, metadata, no invented hard constraints). Assert original full query retained verbatim.
- `prompts/relevance_grade_v1.md`: original query + 1–3 papers (title/abstract/year) → per-paper predicted grade 0–3, *not* human qrels. If abstract unavailable, `insufficient_evidence` flag.
- `prompts/evidence_verify_v1.md`: original query, structured constraint and one paper → `SAT|VIOL|UNK`, evidence field + **verbatim evidence span** from supplied title/abstract, with source record hash. Treat model-generated explanation as untrusted data.
- `prompts/acquisition_query_v1.md`: original full query + **one selected constraint** + related wrong/relevant candidates → at most 2 topic-preserving follow-up queries. Reject a follow-up omitting core positive concepts unless approved by deterministic checks; log rejection.
- Avoid asking Qwen to “detect gaps” directly. `gap`, `uncertainty proxy`, `violation`, and `stop/acquire` are computed **deterministically** from judged matrix.

Example evidence request (fictional fixture):

```json
{
  "query": "scientific QA with RAG, not biomedical QA",
  "constraint": {"id":"C2","polarity":"negative","field":"domain","value":"biomedical QA"},
  "paper": {"canonical_id":"FIXTURE-P2","title":"Biomedical QA with retrieval","abstract":"We evaluate our method on biomedical question answering."}
}
```

Correct expected output: `C2=violated`, evidence exact substring `"biomedical question answering"` (or another exact quote), **never** `satisfied` merely because query includes `not`. A non-biomedical paper with missing abstract should be **unknown** unless source explicitly supports exclusion; absence of keywords does not prove exclusion.

### 6.3 Valid evidence and quality gates

**Evidence procedure:**
1. Resolve claimed source_field to actual raw retrieved provider record.
2. For textual evidence, verify exact substring after safe Unicode whitespace normalization (store original offsets if possible). A matching span only establishes source grounding.
3. Check requested `status` is logically supported: metadata comparison deterministic; content-level entailment comes from Qwen but can be inaccurate. On obvious contradiction set `unknown` + error trace; on ambiguous inference set `unknown`. Never automatically infer `negative constraint satisfied` from *missing mention*.
4. Preserve `unknown` into outputs and metrics; do not count unknown as satisfied.
5. Include `model_version`, `prompt_hash`, `source_record_sha256` and `judge_timestamp` with each decision.

**Dev gate (not a published result):** on a human-reviewed sample of at least ~40–60 candidate–constraint pairs spanning SAT/VIOL/UNK and negation, record confusion matrix and per-class precision/recall. Aim for ≥0.80 precision on predicted **SAT** and **VIOL** (design target, not promise), 0 fabricated evidence spans, and ≥95% valid typed JSON after one retry. If not met, use deterministic metadata-only verification for unsupported types, abstain on content predicates, reduce what is claimed O3 verifies, and document inability to validate semantic judge. Do not move threshold based on final test results.

**No fake calibration:** raw LLM `confidence` field is not used as a probability; ignore it in utility. A calibrated version would require clearly defined positive class, separate train/calibration/evaluation samples, reliability curve + Brier score/ECE, enough observations, and versioned threshold selection. This is P1 only and probably unjustified by trial-scale dev.

---

## 7. EAAA O3 — implementable policy, not renamed ECCL

### 7.1 Concrete task and novelty target

**Input:** original query `q`, original candidate list `P0`, evidence judgments `(paper, constraint) ∈ {SAT, VIOL, UNK}`, *remaining* retrieval/judging budget.

**Output:** one deterministic decision `STOP` or `ACQUIRE(constraint c*, followup queries)`; final ranked papers with explicit unresolved constraints and consumed resource report.

**What is potentially distinctive:** policy operates at the intersection of **per-paper scholarly evidence states**, **hard/negative constraint deficits**, and **measured additional search cost**, with a “stop/abstain” option. This is not guaranteed to be novel; test the system-level usefulness against Adaptive-RAG/AutoSearch-style budget ideas, generic expansion, fixed expansion, and plain constraint-aware reranking.

### 7.2 Per-paper verification and full match

A paper is `verified_full_match=True` **only if** every `hard` positive and metadata constraint is SAT, every `hard` negative condition is SAT in the sense that the exclusion requirement is *supported as satisfied*, and no hard condition is VIOL/UNK. For most negative-content constraints a true SAT may be hard to establish from abstracts; report verified count separately from plausibly relevant count.

Define the following on top of judged candidates whose predicted relevance ≥2 (model threshold chosen on dev):

- `verified_full_count`: count of candidates with all hard constraints SAT.
- `missing_c`: number or weighted share of otherwise plausible candidates with constraint c `UNK` or `VIOL` (but **do not** claim that changing c alone will make them full matches; hard constraints interact).
- `unknown_mass_c`: fraction of relevant shortlisted candidates labeled UNK on c.
- `violation_pressure_c`: fraction labeled VIOL on c, emphasized for negatives.
- `yield_prior_c`: optional **dev-only empirical estimate** of useful acquisitions for c's type. If data too small, use a constant prior across constraints and mark as heuristic; never call it a calibrated probability.
- `expected_cost_c`: number of planned provider calls and papers-to-judge for that action, scaled by fixed dev-only coefficients. Actual cost will be logged for evaluation.

**Core V3 policy (simple, falsifiable, not 5 unconstrained tuned weights):**

\[
Utility(c) = w_g\,Gap(c) + w_u\,Unknown(c) + w_v\,Violation(c)
              + w_y\,YieldPrior(c) - \lambda_{api}\,Calls(c) - \lambda_{judge}\,Judgments(c).
\]

Stop if already ≥`min_verified_full_matches`, no eligible hard constraints, `max_c Utility(c) ≤ τ`, no budget, zero relevant candidates with usable evidence **and** cannot form meaningful targeted query, or a provider failed. Select max utility with deterministic constraint-ID tie break. Threshold and weights are tuned on dev **only**. Follow-up target just one constraint; ≤2 queries; ≤1 round. If multiple constraints jointly block a paper, allow the chosen query to include full positive semantic core and one additional constraint, rather than falsely claiming the chosen one is a sufficient condition.

**Critical anti-overclaim:** `Utility(c)` above is a **heuristic acquisition score**, NOT a statistically verified expected value of information. Do not call the output calibrated or report predicted probabilities as measured acquisition yields.

### 7.3 Policy pseudocode (authoritative behavior)

```python
async def search_papers(req: SearchRequest, variant: str, replay: bool):
    spec = await parse_or_fallback(req.query)
    initial_lists = await get_initial_provider_lists(spec, replay=replay)
    candidates = normalize_dedup_fuse(initial_lists)
    shortlist = shortlist_by_rrf(candidates, cap=12)
    initial_judgments = await judge_new_papers(spec, shortlist)
    # Save immutable initial state shared across B3–B7.
    snapshot_id = save_initial_state(candidates, initial_judgments)

    if variant in {"B0", "B1", "B2", "B3", "B4"}:
        return finalize_variant(variant, spec, candidates, initial_judgments)

    evidence_matrix = make_matrix(initial_judgments)
    decision = deterministic_eaaa_decision(spec, evidence_matrix, budget)

    if variant == "B7":
        # Offline ablation: ignore UNKNOWN as a policy feature, never fake verified output.
        decision = decision_without_unknown_feature(spec, evidence_matrix, budget)

    if variant == "B6":
        # Resource-matched control: consume B5's frozen trigger/action budget,
        # but use generic, not evidence-targeted, follow-up queries.
        decision = shared_trigger_generic_policy(spec, b5_decision_log)

    if not decision.should_acquire:
        return finalize(spec, candidates, initial_judgments, decision)

    queries = make_followups(spec.original_query, decision.constraint_id, max_n=2)
    extra_lists = await followup_retrieve(queries, budget=decision.action_budget)
    new_papers = dedup_against_existing(extra_lists, candidates)
    added_judgments = await judge_new_papers(spec, new_papers[:8])
    return finalize(spec, candidates + new_papers,
                    initial_judgments + added_judgments, decision)
```

**Coding agent note:** this pseudocode describes orchestration; use real typed interfaces, avoid undefined variables. The **initial state is saved before branches**, and Qwen responses from B3/B4 are reused identically by B5/B6/B7 via judgment-cache keyed by `(paper_hash, spec_hash, prompt_hash, model_digest)`.

### 7.4 Controlling the “just search more” confound

Three separate comparisons are **MANDATORY**:

1. **Policy utility:** B4 (no extra acquisition) vs B5 (adaptive). Report quality and **actual resource difference**; B5 may make 0 calls on easy queries.
2. **Targeting benefit:** B5 vs B6 on a **shared trigger set**. For every query selected by the **frozen B5 gate**, B6 must receive the same provider types, same follow-up call slots, same cap on newly judged papers and same *maximum* token allocation; record actual number of candidates, judgments, tokens, latency. On B5 non-triggers, both stop. If same actual work cannot be matched because provider result sizes differ, report the disparity and stratify / sensitivity-check instead of claiming perfect control.
3. **Cost–quality frontier:** optionally force a single extra round for both target/generic on the selected 12 O3 queries, with equal provider-call budgets, and plot gain vs calls/tokens. Report the full paired result, not solely cherry-picked triggered queries.

Additionally test B7 against B5: remove UNKNOWN feature from decision heuristic but **never** label unknown evidence as true. If B7 and B5 rank identically, say so; do not fabricate a benefit of abstention.

### 7.5 Scoring, stop conditions, and semantics

- **Baseline score B3**: model relevance grade 0–3, RRF as tie-breaker; deterministic rank.
- **B4+**: support hard-constraint penalties and separate indicator `verified_full_match`; for final presentation, prefer verified papers, then uncertain, then known violations unless dev evidence strongly says otherwise. Do not choose 5 continuous weights to maximize test nDCG.
- **Metadata conditions** are deterministic comparisons only when metadata fields available; `unknown` if missing or conflicting. A missing DOI/year is not a violation of a field value constraint.
- **Negative constraints**: *absence of biomedical word* is not proof of biomedical exclusion; when sufficient evidence cannot be established, output UNKNOWN and explicitly label incomplete verification.
- **Stop** without paper hallucination when budget exhausted or all good candidates verified. If target has no credible full match, allow empty/partially verified ranked list with diagnostic explanation.
- **Output** includes `acquisition_decision.reason_code`, `estimated_utility` (heuristic), applied extra queries (with provenance), and `unresolved_constraints`.

---
## 8. Evaluation V3 — separate human truth from model predictions

### 8.1 Dataset design and freeze protocol — P0 + HUMAN

**Primary 30 queries**, fixed **before** running final systems:

| Category | Count | Example intent (illustrative; not a frozen test query) |
|---|---:|---|
| Simple lexical / semantic | 5 | Papers about contrastive learning for scientific text retrieval |
| Navigational | 4 | Identify an identifiable named paper or known result |
| Metadata | 4 | Publication year, author, venue, date cutoff |
| Compositional | 7 | Scientific QA + RAG + expert benchmark + year range |
| Exclusion / negative | 5 | GNN for paper ranking excluding citation-network methods |
| Emerging / rare | 3 | Recent niche task, few publications |
| Cross-disciplinary | 2 | Method with differing terminology across communities |
| **Total** | **30** | |

**Development:** 10–12 other queries, not duplicates/near-paraphrases of primary 30. Human pilot is separate; don't re-use pilot as pristine test if used to choose models/prompts. If pre-made LitSearch or AstaBench samples are used for development, record their role and benchmark contamination risk.

`eval/queries_test_v1.jsonl` schema:

```json
{
  "query_id": "T-001",
  "query": "illustrative, replace with a human-frozen research need",
  "category": "compositional",
  "authoring_date": "2026-11-23",
  "intended_constraints": ["C1", "C2", "C3"],
  "query_source": "human-authored",
  "frozen": false
}
```

**Example only; coding agent must NOT mistake this as a real test item.** `freeze_eval.py` validates category counts, no duplicate IDs, records checksum of test JSONL and rubric SHA in `artifacts/eval_manifest.json`. Freeze as early as Day 2; subsequently test-only reads. Any test edits create a new version (`v2`) and a documented deviation.

### 8.2 Live baseline protocol — HUMAN, not automatable by agent

**Primary comparison:** exact same natural-language query typed into Asta UI and Google Scholar browser, plus Our Agent. Default relevance sort, consistent browser profile and locale, no ad hoc query optimization, record `timestamp_utc`, search settings, URL/title/identifier/rank/excerpts/screenshot when permitted, and what the UI visibly showed. All claims about live systems derive from this observation only.

**Google Scholar**: manual browser use; no Selenium scraping, CAPTCHA bypass or bulk automated collection. For a sensitivity experiment only, pre-register at most 10 deterministic keyword formulations for Google Scholar and compare *separately*, not mixed into primary.

**Asta**: live product UI != frozen open-source implementation; no claims about exact production internal LLM or retrieval sources unless officially verified. Record when product returns fewer than 10 papers; do not pad with fabricated entries.

**Collection CSV:** `system,query_id,rank,raw_title,raw_url,raw_doi,raw_authors,raw_year,query_sent,system_sort,visit_utc,source_screenshot_path,operator_notes`. For a system with unavailable results record a row in `external_collection_errors.jsonl` instead of omitting the query silently.

### 8.3 Human annotation + pooling without exploding workload

**Primary O1/O2 pool:** union top-10 from Asta, Google Scholar, **B5 Our Agent** for each of 30 queries; conservative DOI/title dedup, shuffle IDs, hide system/rank from annotator. At most **900 pre-dedup query–paper entries** (30×3×10); dedup may reduce, but real effort still significant. Estimate ~10–25+ hours depending on actual unique count and abstract availability; *measure pilot speed* and adjust staffing, not evidence.

**O3 pool only on 12 preselected hard queries:** augment those 12 with union top-10 of B4, B6, B7 (and B2 if affordable) to prevent evaluation bias against an internal variant. Thus added *pre-dedup* entries ≤12×(3 or 4)×10; may increase human load. If cannot judge a paper, mark `unjudged`; **do not set label to 0**. For O3 constraint metric, add `SAT/VIOL/UNK` only to the distinct papers appearing in top-5 of B4/B5/B6/B7 for these 12 queries; cache judgments by `(query_id,paper_id,constraint_id)`. This is still potentially ~12×20×4 = 960 cells before dedup: budget a pilot and prioritize human annotation, not UI polish.

**Human relevance rubric:**

- `0`: irrelevant.
- `1`: marginally/contextually relevant.
- `2`: substantially relevant but missing one material condition.
- `3`: highly relevant, addresses the information need and required constraints (based on accessible evidence).
- `unjudged`: not reviewed / insufficient access to judge, never silently converted into 0.

Constraint labels: `SAT`, `VIOL`, `UNK`; label `UNK` where title/abstract insufficient to decide, particularly for negative constraints. Evidence field contains paper title/abstract phrase or deterministic metadata field (not model explanation alone).

**Consistency:** if only one human, blind second-pass audit ~20–25% of sampled paper/query pairs and record disagreement rates; call it self-consistency, **not** inter-annotator agreement. If two independent judges available, compute Cohen's κ / weighted κ after independent labeling and adjudicate disagreements in separate file.

**Pool-depth sensitivity (P1):** 10 randomly selected queries, add ranks 11–20 from at least one system, judge additions, recalculate selected metrics. If conclusion changes, explicitly discuss incomplete pooling bias.

### 8.4 Evaluation matrix and scientifically honest comparisons

| ID | Retrieval / ranking | Variables isolated | Dataset used |
|---|---|---|---|
| **B0** | S2 relevancy only | Single API baseline | O3 subset if labeled, else qualitative |
| **B1** | S2 + OpenAlex lexical + RRF | Multi-provider contribution | O3 subset |
| **B2** | B1 + OpenAlex semantic | Hosted semantic contribution | O3 subset; only if provider enabled |
| **B3** | B2 + Qwen relevance grade | LLM relevance contribution | O3 subset |
| **B4** | B3 + SAT/VIOL/UNK constraint-aware ranking; **no extra calls** | Evidence verification | O3 subset |
| **B5** | B4 + **EAAA** (0 or 1 adaptive round) | Adaptive acquisition end-to-end | **30 query external comparison** + O3 subset |
| **B6** | B4 + generic follow-up on **B5 shared triggers / work budget** | Specific targeting vs generic extra search | O3 subset |
| **B7** | B5 without unknown-driven decision feature (offline ablation) | Role of explicit unknown/abstention | O3 subset |

**Crucial correction from V1:** do not claim nDCG for B0–B7 on all 30 if their candidates were not included in the judged pool. An unjudged paper makes qrels incomplete. Report **query coverage, judged-at-k**, and calculate internal ablations on the fully judged 12-query O3 pool. If some top-10 still unjudged, request further judgments or clearly mark metric as partial; never silently interpret all unjudged as irrelevant.

**Do not conflate B5 vs Asta with method-level evidence.** B5 vs Asta/Scholar is end-to-end, black-box system comparison. B4/B5/B6/B7 are internal controls on the *same* Qwen and underlying providers.

### 8.5 Metrics, definitions, confidence, and cost

**Primary retrieval:** `nDCG@10`, human grade 0–3; show per-query values and subgroup means, and indicate incomplete qrels. `Precision@5` with definition relevant = human grade ≥2; `MRR@10` for navigational only; `pooled judged Recall@10` when qrels contain sufficiently complete judged pool (never claim absolute corpus recall).

**O3:**

- `VerifiedHardConstraint@5` = proportion of returned top-5 papers with every hard user constraint **human-verified satisfied**, with UNKNOWN not SAT. Also report proportion of queries with ≥1 such paper (`AnyVerified@5`) to avoid gaming via overly conservative ranking.
- `NegativeViolation@5` = number of top-5 candidates human-labeled **VIOL** on any negative constraint, divided by the number of eligible evaluated positions. Report `UNK@5` separately; a system that outputs only unknown should not be considered safe/successful.
- `Unknown@5`, `abstention_rate`, `% candidates with evidence spans`, `evidence_quote_validity` (automatic), `evidence_entailment_accuracy` (human audited).
- `AcquisitionYield` = number of **new distinct human-relevant papers (grade≥2)** contributed by follow-up divided by **actual extra HTTP provider calls** (not cap); define denominator-zero handling as `n/a`.
- Cost: actual provider requests including retries, OpenAlex credits, candidates judged by Qwen, input/output tokens, cache hit status, cold/warm latency. Plot per-query quality against actual work. If Ollama usage API does not expose tokens, record explicit unavailable status or audited approximation (not pretend exact).

Stats: paired bootstrap 95% confidence intervals on **query-level differences**, at least 2000 replicates with frozen random seed; optional paired permutation test. With N=12 on O3, label CIs wide/exploratory, show **paired dots/line-by-query and category breakdown**, avoid strong significance claims. Report both negative and positive results and query-level examples selected by a predeclared representative procedure rather than only wins.

### 8.6 Leakage and frozen reproducibility

- `configs/frozen_eval.yaml`, `eval/queries_test_v1.jsonl`, `eval/rubric_v1.md` and all prompt files must be checksumed **before final tests**.
- `artifacts/run_manifest.json` records exact git SHA, Ollama digest, provider requests, snapshot hashes, config/prompt hashes, system time UTC, OS and CUDA version.
- Run each B0–B7 against same initial snapshot. Use `replay` mode when computing ranking metrics so provider drift isn't a confound. Store provider results of additional queries by action ID; B5 and B6 cannot share follow-up candidate snapshots unless queries identical, but must share original snapshots.
- Do not use external baseline results to tune ranking parameters or hand-select positive examples. Human judges must not see a paper's originating system/rank.
- AstaBench PaperFindingBench validation is **secondary**, no direct substitution for live Asta/Scholar comparison, and no test split used to guide design.

---

## 9. API, deployment, logging and user-visible semantics

### 9.1 Required endpoints

- `POST /v1/search` → typed `SearchResponse`, accepts `SearchRequest` and chooses `mode=baseline|default|full` (experiment variants via **CLI/config**, not unauthenticated arbitrary public flags).
- `GET /health` → status of web process and separate capabilities (`ollama`, `s2`, `openalex`, `openalex_semantic`) with `ok|degraded|disabled`; never expose secrets.
- FastAPI generates `/docs`. `GET /metrics`, `/papers/{id}`, SSE/UI are **P1** only.

Error semantics: HTTP 422 invalid request; HTTP 200 with `warnings`/`degraded_components` for partial source availability; HTTP 503 if all configured providers fail and no replay cache available; valid empty search should return 200 with empty papers and explanation. Timeout must terminate within configured hard cap. Cap `k` and query length. No uncaught 500s for expected 429/timeout/empty abstract.

### 9.2 Minimal repeatable run commands (implement, then verify)

```bash
uv sync --frozen
cp .env.example .env  # fill actual S2 and OpenAlex keys, never commit .env
ollama pull qwen3:4b-q4_K_M
uv run uvicorn paperfinder.api:app --host 127.0.0.1 --port 8000
curl --fail -X POST http://127.0.0.1:8000/v1/search \
  -H 'content-type: application/json' \
  -d '{"query":"recent papers using retrieval augmented generation for scientific literature search", "k": 5}'
uv run pytest -q
uv run ruff check .
```

Offline test must work with no network credentials:

```bash
uv run python -m paperfinder.cli replay --query-id DEV-001 --variant B4
uv run python -m paperfinder.cli eval --split o3 --replay --variants B4,B5,B6,B7
```

These command names are **acceptance contracts to implement**, not claims that they already exist. The agent may adjust exact CLI names only when documenting the change and updating tests/README.

### 9.3 Replay and telemetry schema

Store JSONL in `artifacts/runs/{run_id}/trace.jsonl`; one event per start/end of node/action:

```json
{
  "run_id": "fixture-run",
  "query_id": "DEV-001",
  "timestamp_utc": "EXAMPLE_TIMESTAMP",
  "stage": "acquire",
  "action": "STOP",
  "reason": "low_utility",
  "selected_constraint_id": null,
  "provider_http_calls_actual": 0,
  "papers_new_unique": 0,
  "llm_papers_judged": 0,
  "llm_tokens_in": null,
  "llm_tokens_out": null,
  "openalex_credits": null,
  "elapsed_ms": null,
  "snapshot_sha256": "FIXTURE_HASH"
}
```

Store source HTTP request *without credentials*, provider response SHA, normalized result SHA, query sent, candidate ranks, model prompt hash, relevance judgments and evidence. Support a deterministic trace-replay helper that can identify which action produced any final paper.

---

## 10. Required tests — named fixtures with acceptance predicates

| Test ID | Fixture / failure injected | PASS predicate |
|---|---|---|
| T01 | S2 normal relevance response | Correct title/IDs/source ranks and source snapshot |
| T02 | OA lexical normal work list | IDs, year, abstract inverted index decoded |
| T03 | OA semantic + legal year filter | One search mode only; filter serialized; result ranked |
| T04 | OA semantic + unsupported filter | Fails validation or safe fallback, never silent invalid query |
| T05 | S2 429 and `Retry-After` | Retries bounded; actual call counter increments |
| T06 | OA credit budget / 429 | Semantic disabled with warning; B2 not mislabeled as full semantic |
| T07 | Both scholarly APIs down | HTTP 503 or permitted replay; no invented papers |
| T08 | Missing abstract / null fields | Unknown semantic constraint, no crash |
| T09 | Duplicate DOI across S2/OA | One canonical paper, both provenance sources retained |
| T10 | Same title but different DOI/year | Conservative no false merge |
| T11 | LLM returns invalid JSON | One retry then typed fallback |
| T12 | LLM claims evidence not in source | Reject span → status unknown; evidence validity > model assertion |
| T13 | Negative biomedical exclusion | Explicit biomedical evidence → VIOL; silence → UNK |
| T14 | Year >2022, paper 2021 | Metadata VIOL without LLM |
| T15 | Citation/preprint metadata conflict | Mark conflict and abstain if relevant |
| T16 | No remaining budget | EAAA stops, no HTTP call after budget exhaustion |
| T17 | All hard constraints verified | EAAA stop, no extra query |
| T18 | High unknown for hard constraint | EAAA chooses documented gap if utility above threshold |
| T19 | Same utility two constraints | Deterministic tie-break; same replay outcome |
| T20 | Follow-up omits semantic core | Query rejected; safe fallback or stop |
| T21 | Max 1 round; retry error | Never >1 acquisition round; retries counted |
| T22 | B4 vs B5 original snapshot | Identical initial candidate lists/judgments |
| T23 | B5 vs B6 control | Same B5 trigger set; actual work recorded |
| T24 | Unjudged paper in qrels | Not treated as human grade 0 |
| T25 | Fake exact quote in fixture | Evidence validator rejects |
| T26 | Qwen unavailable | Baseline mode returns degraded source-only results |
| T27 | Re-run offline replay | Identical serialized ranked paper IDs for same snapshots, config and judgments |
| T28 | CLI test dataset freeze | Fails on changed SHA after freeze |
| T29 | External collection incomplete | Missing systems/queries explicitly flagged |
| T30 | Eval bootstrap seed | Identical CI across repeated offline runs |

Testing layers: unit tests offline and deterministic; integration tests with mock HTTP and recorded provider response fixtures; small online smoke tests (Day 1/4 only); semantic verifier tests validated by human on dev; e2e API test with actual model/provider after gates pass. No reliance on network for normal CI.

---
## 11. Task backlog for coding agent — execute dependencies in order

> **Execution rule:** Each ticket must be committed with tests and a `docs/progress.md` entry. File paths below are contracts; if altered for a valid reason, record renames and update imports/tests/README. **HUMAN** ticket must never be marked done based on synthetic placeholders.

### Phase A — feasibility and scientifically valid setup (Days 1–2)

#### T001 [P0] Research and prior-art audit — 3h
- **Depends:** none.
- **Subtasks:** read source PDF + V1 + V2 critique; examine [Asta OSS](https://github.com/allenai/asta-paper-finder) README and workflow; verify AstaBench/LitSearch/Stage-Aware/CoveR/E-SENS/MultiConIR/ExcluIR/Adaptive-RAG/AutoSearch. Write `docs/research_evidence.md` columns `(claim, exact paper URL/DOI, what source says, architecture implication, unsupported claim)`.
- **Deliver:** `docs/research_evidence.md`, `docs/novelty_matrix.md`, `docs/source_verification.md`.
- **Example:** “Asta OSS manually-coded pipeline” → cite README; “production uses Qwen” → **UNKNOWN, do not claim**.
- **DONE:** ≥12 relevant exact paper/repo references verified; separate evidence from inference; no placeholder citations; maintain explicit overlap/limits for EAAA.

#### T002 [P0] Environment / Ollama / API day-one smoke — 4h
- **Depends:** none.
- **Subtasks:** Python3.11, `uv`, initialize package; read `nvidia-smi`, system RAM; pull exact Ollama model tag; check structured JSON on small schema; obtain/validate S2/OpenAlex credentials; run one S2, one OA lexical, one OA semantic + allowed filter request. Measure 429/backoff and credit headers where exposed.
- **Deliver:** `pyproject.toml`, `uv.lock`, `.env.example`, `scripts/smoke_providers.py`, `scripts/smoke_ollama.py`, `artifacts/smoke/` (redacted), `docs/feasibility.md`.
- **Example:** if OA semantic returns account quota failure, set `semantic_enabled=false` in dev config and record failure code rather than silently switching to lexical under same experimental name.
- **DONE:** runnable scripts, actual hardware/model/API evidence; explicit GO/NO-GO for OA semantic and Qwen JSON; no secrets in artifacts.

#### T003 [P0, HUMAN] Benchmark taxonomy and pilot observations — 5–7h
- **Depends:** T001.
- **Subtasks:** select 10–12 dev and 30 test query intents, 12 O3 subset IDs; manual pilot 5–8 queries using live Asta/Google Scholar; write relevance rubric; decide time/locale/UI protocol; choose fixed ordering/collection sheet.
- **Deliver:** `eval/queries_dev.jsonl`, `eval/queries_test_v1.jsonl`, `eval/rubric_v1.md`, `eval/o3_subset_ids.txt`, `eval/external_collection_template.csv`, `docs/benchmark_protocol.md`, `artifacts/eval_manifest.json`.
- **Example:** one metadata query and one negative query verified syntactically before freeze. No ground-truth papers written by LLM.
- **DONE:** category counts exactly 30; 12 O3 IDs predeclared; no dev/test near duplicates; hash freeze; ≥5 actual human-observed pilot examples or mark `HUMAN_BLOCKED` (cannot mark full DONE).

#### T004 [P0] Typed domain model, fixture IDs, reproducibility base — 3h
- **Depends:** T002.
- **Subtasks:** implement §4 models; safe enums and validators, stable fingerprints/hash, explicit unknown, correct defaults; fixture factory with clearly synthetic IDs.
- **Deliver:** `src/paperfinder/schemas.py`, `src/paperfinder/hashing.py`, `tests/test_schemas.py`.
- **DONE:** `pytest tests/test_schemas.py` passes; rejects wrong enum/invalid k; exact `original_query` preserved; qrels separate from predictions.

### Phase B — robust scholarly retrieval and baseline (Days 3–4)

#### T005 [P0] HTTP base client, limiter, cache, record/replay — 5h
- **Depends:** T002, T004.
- **Subtasks:** shared AsyncClient, timeouts, retry/backoff and `Retry-After`; per-source limiter; redacted request signature; SQLite response metadata + raw JSON snapshots; atomic writes; offline replay; actual call counters.
- **Deliver:** `src/paperfinder/retrieval/base.py`, `src/paperfinder/cache.py`, `src/paperfinder/telemetry.py`, `tests/test_http_retry_cache.py`.
- **DONE:** offline tests 429/503/timeouts pass; replay makes zero network calls; every response trace includes provider action hash; no keys in snapshots.

#### T006 [P0] Semantic Scholar relevance provider — 3h
- **Depends:** T005.
- **Subtasks:** `/paper/search`, selected `fields`, result normalization including external IDs, optional paper metadata enrichment behind separate quota budget.
- **Deliver:** `src/paperfinder/retrieval/s2.py`, fixtures, `tests/test_s2.py`.
- **DONE:** real smoke returns at least one verifiable paper for known dev query; offline missing-field/429/empty tests pass; source rank retained.

#### T007 [P0] OpenAlex lexical provider — 3h
- **Depends:** T005.
- **Subtasks:** `/works?search=`, source fields, inverted abstract reconstruction, DOI/IDs; key and credit trace, filters limited to documented values.
- **Deliver:** `src/paperfinder/retrieval/openalex.py`, fixtures, `tests/test_openalex_lexical.py`.
- **DONE:** normal/empty/missing abstract tests pass; 1 live smoke; no invalid mixed search parameters.

#### T008 [P0-gated] OpenAlex semantic provider — 3h
- **Depends:** T002, T007.
- **Subtasks:** semantic request builder, allowed metadata filters, query length clamp, 1-rps limiter, credit accounting; fallback when smoke fails.
- **Deliver:** same adapter + `tests/test_openalex_semantic.py`, `docs/openalex_semantic_gate.md`.
- **DONE:** if gate passed: query plus verified filter returns expected-shaped works and no second search mode; 429/credit shortage gracefully degrades. If gate failed: documented skip with `semantic_disabled` and no false B2 results.

#### T009 [P0] Canonicalization, conservative dedup, RRF and baseline runner — 5h
- **Depends:** T006, T007, T008 or documented skip.
- **Subtasks:** DOI/ID normalization and merge, conflicting metadata tracker; combine provider ranked lists; RRF formula and deterministic sorting; B0/B1/B2 flags; per-paper source-rank details.
- **Deliver:** `src/paperfinder/normalization.py`, `src/paperfinder/fusion.py`, `tests/test_dedup_fusion.py`, `configs/ablations.yaml`.
- **DONE:** T08/T09/T10 fixtures pass; B0/B1/B2 produce ranked *real* papers; RRF values match hand-calculated fixture; stable replay.

### Phase C — single local LLM + service (Days 4–6)

#### T010 [P0] Qwen client with schema and GPU budget — 4h
- **Depends:** T002, T004.
- **Subtasks:** Ollama async chat with `format=JSON Schema`; serialize calls on one model; deterministic seeds where supported, low temperature, output cap; report prompt/response token metrics if available; Qwen fallback; context-pack truncation.
- **Deliver:** `src/paperfinder/llm/client.py`, `tests/test_llm_client.py`, `artifacts/smoke/ollama_resource_report.json`.
- **DONE:** no OOM in smoke; JSON success measured; one invalid response retry at most; one GPU inference in flight; model digest logged.

#### T011 [P0] Query parser and stage-aware planning — 4h
- **Depends:** T004, T010.
- **Subtasks:** version `query_parse_v1.md`, `QuerySpec` validation; preserve full query; separate hard vs soft constraints and metadata; constrained fallback; parse 10–12 dev fixtures.
- **Deliver:** `src/paperfinder/planner.py`, `src/paperfinder/llm/prompts/query_parse_v1.md`, `tests/test_query_parser.py`.
- **DONE:** valid schema on dev ≥95% after one retry (target); spot-check polarity/metadata errors; no loss of original query.

#### T012 [P0] Thin LangGraph and FastAPI end-to-end — 5h
- **Depends:** T009, T011.
- **Subtasks:** 6 nodes `parse/retrieve/fuse/judge/acquire/finalize`; FastAPI `/v1/search`, `/health`, error/warning scheme; baseline branch works without Qwen; 150-s hard request budget.
- **Deliver:** `src/paperfinder/graph.py`, `src/paperfinder/api.py`, `tests/test_api_e2e_offline.py`.
- **DONE:** `curl` with dev query returns valid `SearchResponse`; B1 works when Ollama unavailable; failure cases get 200 degraded or 503 correctly.

#### T013 [P0] Local Qwen relevance grading — 4h
- **Depends:** T010, T012.
- **Subtasks:** batch 1–3 papers per prompt, bounded abstract length, grade 0–3, cache keyed by query+paper+prompt+model, deterministic ranking with RRF fallback.
- **Deliver:** `src/paperfinder/ranking/qwen_rerank.py`, `prompts/relevance_grade_v1.md`, `tests/test_rerank.py`.
- **DONE:** B3 works end-to-end; handles missing abstract gracefully; measured wall clock/JSON failure rate in dev; predictions not mislabeled human judgments.

#### T014 [P0] Evidence-grounded constraint judge — 6h
- **Depends:** T011, T013.
- **Subtasks:** deterministic metadata checks; version evidence prompt; parse SAT/VIOL/UNK; literal-span validator; unknown fallback; negative fixtures; no model-generated citations.
- **Deliver:** `src/paperfinder/verification.py`, `prompts/evidence_verify_v1.md`, `tests/test_evidence_verifier.py`.
- **DONE:** T12/T13/T14/T25 pass; B4 runnable; every visible evidence span maps to source raw record; unknown retained.

#### T015 [P0, HUMAN] Human-vs-Qwen dev reliability gate — 4–6h
- **Depends:** T014.
- **Subtasks:** 40–60 dev paper×constraint pairs stratified by polarity/status; blind human labels; compare Qwen precision/recall and evidence span validity; record failure taxonomy; choose conservative fallback if judge unreliable.
- **Deliver:** `eval/dev_verifier_labels.jsonl`, `artifacts/eval/dev_judge_confusion.csv`, `docs/model_reliability_gate.md`.
- **DONE:** actual human review completed; model errors quantified; explicit GO/NO-GO; no claim “calibrated” without empirical calibration.

### Phase D — EAAA, controls and pre-freeze (Days 6–8)

#### T016 [P0] Deterministic evidence-state features and EAAA utility — 5h
- **Depends:** T014.
- **Subtasks:** compute `verified_full_count`, `missing_c`, `unknown_mass`, `negative_pressure`, `yield_prior`, estimated cost; no implicit LLM gap judge; dev-only utility coefficients; deterministic tie-break; stop decisions.
- **Deliver:** `src/paperfinder/policy/features.py`, `src/paperfinder/policy/eaaa.py`, `configs/eaaa.yaml`, `tests/test_eaaa_policy.py`.
- **DONE:** T16/T17/T18/T19 pass; *identical* matrix/budget → *identical* policy; no retrieval on stop; logs every feature and threshold.

#### T017 [P0] Topic-preserving targeted follow-ups — 4h
- **Depends:** T016, T011.
- **Subtasks:** choose one constraint; generate ≤2 targeted/contrastive follow-ups; preserve original semantic core; screen unsupported exclusions; limit provider calls; dedup new candidates and only judge novel papers.
- **Deliver:** `src/paperfinder/policy/query_actions.py`, `tests/test_followups.py`, `prompts/acquisition_query_v1.md`.
- **DONE:** T20/T21 pass; one round maximum; no duplicate paper re-judged in same model/prompt context; query trace reproducible.

#### T018 [P0] B5 EAAA integrated, B6 generic control, B7 unknown ablation — 5h
- **Depends:** T016, T017, T012.
- **Subtasks:** initial state immutable snapshots; variant drivers B4/B5/B6/B7, resource-matched triggers, actual work accounting, scoring; B7 offline only; visualize 2 contrasting dev cases.
- **Deliver:** `src/paperfinder/experiments/variants.py`, `eval/run_ablation.py`, `tests/test_ablation_isolation.py`.
- **DONE:** B4–B7 replay on same dev input; initial judgments hashes same; B5/B6 trigger matching check; cost logs show actual calls/judgments/tokens, not just budgets.

#### T019 [P0] Freeze prompts/configs and evaluator pre-registration — 3h
- **Depends:** T015, T018, T003.
- **Subtasks:** choose dev-only parameters, define all metrics and system variants, lock files and SHA; commit freeze manifest; run dry-run offline evaluation with synthetic labels to validate evaluator (never use these synthetic labels for published results).
- **Deliver:** `configs/frozen_eval.yaml`, `artifacts/freeze_manifest.json`, `docs/eval_preregistration.md`, `docs/deviations.md`.
- **DONE:** no tests relying on network; evaluator catches unjudged items; human agrees protocol; all final run hashes pinned.

### Phase E — externally observed comparison and human qrels (start Day 1, finish Days 9–12)

#### T020 [P0, HUMAN] Live Asta/Google Scholar observations and result capture — 12–18h spread over Days 1–9
- **Depends:** T003 template; can start pilot before code.
- **Subtasks:** manually collect exact query top-10 per system on 30 frozen queries; record title/url/DOI/rank/settings/time and error cases; never automate Scholar browsing.
- **Deliver:** `eval/external/asta_live.csv`, `eval/external/google_scholar_live.csv`, `eval/external/collection_log.md`, screenshot folder when permitted.
- **DONE:** 30×2 query-system status entries either observed or marked error; raw ranking provenance; no guessed output. Coding agent may prepare forms but **human must collect**.

#### T021 [P0] Run frozen local variants and pool candidates — 5h
- **Depends:** T019, T020 data for final pool.
- **Subtasks:** run B5 on 30 frozen queries, run B0–B7 on 12 O3 subset with replay; collect raw snapshots; build union primary pool and O3 extended pool, dedup conservatively and blind source/rank; generate annotation CSV/interface.
- **Deliver:** `artifacts/runs/`, `eval/pool_primary.jsonl`, `eval/pool_o3.jsonl`, `eval/annotation_blind.csv`.
- **DONE:** query ID/system rank completeness checks; all candidates have canonical ID or explicit unresolved identity flag; annotators cannot infer origin from table columns.

#### T022 [P0, HUMAN] Human qrels and constraint annotation — 18–30h, prioritize staffing
- **Depends:** T021.
- **Subtasks:** grade primary blinded pool 0–3; constraint matrix on 12 O3 queries (top-5 pooled variants), evidence if available; adjudicate unknowns; second-pass self-audit 20–25% if one human; track judgments/hour after first 30 items.
- **Deliver:** `eval/qrels_human_v1.jsonl`, `eval/constraint_labels_human_v1.jsonl`, `eval/audit_of_judgments.jsonl`, `docs/annotation_limitations.md`.
- **DONE:** all top-10 primary results have human labels or explicit `unjudged` and reasons; complete scored O3 subset; aggregate unjudged-at-k reported, not silently scored as 0. If not finished on schedule, block claims depending on missing labels.

### Phase F — evaluation, research evidence, final deliverables (Days 12–15)

#### T023 [P0] Metrics and resource-matched ablation statistics — 5h
- **Depends:** T022, T018.
- **Subtasks:** nDCG@10, P@5, pooled judged Recall@10, MRR navigational, O3 verified@5, negative violation, unknown/abstention, acquisition yield, cost/query; bootstrap CI; compare shared triggers B5/B6 and cost–quality.
- **Deliver:** `eval/metrics.py`, `eval/statistics.py`, `eval/compare_variants.py`, `artifacts/tables/`, `tests/test_metrics.py`.
- **DONE:** known hand-calculated fixtures match; separate primary 30 vs O3 12 tables; run hashes and unjudged coverage attached; no fabricated metrics.

#### T024 [P0] Counterfactual, error taxonomy and novelty audit — 4h
- **Depends:** T023.
- **Subtasks:** negative/no-negation paired-query sensitivity on dev or predeclared counterfactual set; explain changed ranks; categorize lexical, semantic, metadata, verifier, source coverage, wrong abstain, wasted acquisition; compare prior art again and narrow claim.
- **Deliver:** `artifacts/figures/`, `docs/error_analysis.md`, `docs/novelty_matrix_final.md`.
- **DONE:** ≥5 specific trace-backed failure cases (or state less if insufficient), no claim extrapolating from two wins; show trade-offs and observed limitations.

#### T025 [P0] README, packaging, clean machine smoke — 4h
- **Depends:** T018, T023.
- **Subtasks:** quickstart, env vars, Ollama setup, exact API key requirements, `.env.example`, commands to search and replay, mode descriptions, sample real output with source and run ID, no secrets; Linux/Windows WSL hints.
- **Deliver:** `README.md`, `docs/architecture.md`, release `uv.lock`, `scripts/reproduce.sh`.
- **DONE:** clean clone + `uv sync --frozen`, offline tests, replay and (with keys) live search succeed following README; no manual undocumented edits.

#### T026 [P0, HUMAN] ≤6-page research report — 7–9h
- **Depends:** T023, T024, T025, T020.
- **Subtasks:** write O1 observation and SOTA with direct evidence; O2 design, implementation and fair external comparison; O3 policy, prior art, ablations, resource costs, limitations and AI usage; references separate.
- **Deliver:** `report/report.tex` or `.md`, final PDF ≤6 pages excluding refs.
- **DONE:** every claim traced to actual source or run; paper links verified; C1.1–C3.3 covered; no hypothetical results presented as fact.

#### T027 [P0, HUMAN] 5-minute demonstration video — 4–6h
- **Depends:** T025, T026.
- **Subtasks:** storyboard: 0:00–0:40 problem/O1, 0:40–1:20 architecture, 1:20–2:50 live/recorded service demo, 2:50–3:50 EAAA difficult query with evidence/decision, 3:50–4:40 evaluation+ablation, 4:40–5:00 limitations; screen record actual runnable flow.
- **Deliver:** `deliverables/demo.mp4`, captions/outline optional.
- **DONE:** ~5 min, legible figures, real API response or clearly labeled replay, includes O1/O2/O3, not an animation posing as real system.

#### T028 [P0] Release manifest / compliance audit — 2h
- **Depends:** T025, T026, T027.
- **Subtasks:** pin commit SHA and model digest; export reproducibility manifest, check report page count, code/test commands, README, video existence, rubric-to-evidence matrix, secrets scan.
- **Deliver:** `deliverables/SUBMISSION_CHECKLIST.md`, `artifacts/release_manifest.json`.
- **DONE:** every Cazoodle criterion has verified artifact link; no sensitive credentials; `pytest` and `ruff` pass; no ungrounded benchmark numbers.

### Optional only after P0

#### T029 [P1] AstaBench validation smoke — 3–5h (attempt early Day 2)
- Inspect official `asta-bench` PaperFindingBench validation task and scoring schema. If environment/setup time >2h, record blocker and defer. Never silently substitute AstaBench public snapshot for live production.
- **DONE:** a real validation item executes/scoring is reproducible **or** a documented gated skip.

#### T030 [P1] CPU BGE reranker diagnostic — 4–6h
- Try [BAAI/bge-reranker-v2-m3](https://huggingface.co/BAAI/bge-reranker-v2-m3) on CPU **sequentially** if system RAM permits. Compare dev quality and latency vs Qwen relevance; do not change B3 frozen baseline after seeing test.
- **DONE:** explicit CPU RAM/time benchmark; separate variant `B3b`; do not claim the model is deployed when disabled.

#### T031 [P1] arXiv and citation expansion only on measured recall gaps — 5–8h
- Add only if dev error analysis proves a concrete source coverage failure. Preserve API politeness, paper versions and resource budget.
- **DONE:** coverage gain per additional request is demonstrated on dev, tests pass; evaluated as P1 and not mislabeled core B5.

---
## 12. Repository tree to create (minimum P0 + artifacts)

```text
paper-finder-agent/
├── README.md
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
├── configs/
│   ├── default.yaml
│   ├── eaaa.yaml
│   ├── ablations.yaml
│   └── frozen_eval.yaml
├── src/paperfinder/
│   ├── __init__.py
│   ├── api.py
│   ├── cli.py
│   ├── graph.py
│   ├── schemas.py
│   ├── settings.py
│   ├── hashing.py
│   ├── normalization.py
│   ├── fusion.py
│   ├── cache.py
│   ├── telemetry.py
│   ├── planner.py
│   ├── verification.py
│   ├── retrieval/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── s2.py
│   │   └── openalex.py
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── client.py
│   │   └── prompts/
│   │       ├── query_parse_v1.md
│   │       ├── relevance_grade_v1.md
│   │       ├── evidence_verify_v1.md
│   │       └── acquisition_query_v1.md
│   ├── ranking/
│   │   ├── __init__.py
│   │   └── qwen_rerank.py
│   ├── policy/
│   │   ├── __init__.py
│   │   ├── features.py
│   │   ├── eaaa.py
│   │   └── query_actions.py
│   └── experiments/
│       ├── __init__.py
│       └── variants.py
├── eval/
│   ├── queries_dev.jsonl
│   ├── queries_test_v1.jsonl
│   ├── o3_subset_ids.txt
│   ├── rubric_v1.md
│   ├── external_collection_template.csv
│   ├── external/
│   │   ├── asta_live.csv                 # Human-provided, must not auto-fill
│   │   └── google_scholar_live.csv       # Human-provided, must not auto-fill
│   ├── qrels_human_v1.jsonl              # Human-provided
│   ├── constraint_labels_human_v1.jsonl # Human-provided
│   ├── run_ablation.py
│   ├── metrics.py
│   ├── statistics.py
│   └── compare_variants.py
├── tests/
│   ├── fixtures/
│   ├── test_schemas.py
│   ├── test_http_retry_cache.py
│   ├── test_s2.py
│   ├── test_openalex_lexical.py
│   ├── test_openalex_semantic.py
│   ├── test_dedup_fusion.py
│   ├── test_llm_client.py
│   ├── test_query_parser.py
│   ├── test_api_e2e_offline.py
│   ├── test_rerank.py
│   ├── test_evidence_verifier.py
│   ├── test_eaaa_policy.py
│   ├── test_followups.py
│   ├── test_ablation_isolation.py
│   └── test_metrics.py
├── scripts/
│   ├── smoke_ollama.py
│   ├── smoke_providers.py
│   ├── freeze_eval.py
│   └── reproduce.sh
├── docs/
│   ├── progress.md
│   ├── source_verification.md
│   ├── research_evidence.md
│   ├── novelty_matrix.md
│   ├── model_reliability_gate.md
│   ├── benchmark_protocol.md
│   ├── eval_preregistration.md
│   ├── architecture.md
│   ├── error_analysis.md
│   ├── ai_usage_log.md
│   └── deviations.md
├── artifacts/                        # Large data; retain checksums / ignore secrets
│   ├── smoke/
│   ├── provider_snapshots/
│   ├── runs/
│   ├── tables/
│   └── figures/
├── report/
│   └── report.tex
└── deliverables/
    ├── demo.mp4
    └── SUBMISSION_CHECKLIST.md
```

**Artifact privacy/reproducibility:** no API secrets; snapshots may contain provider terms and rate-limit metadata. Commit small public fixtures and `manifest.json` with hashes; put large raw data in Git LFS or separately archived if provider ToS permits. README should explain what can be regenerated and what must be provided by a human.

---

## 13. 15-day execution schedule and GO/NO-GO gates

**Workload note:** full manual baseline collection + relevance/constraint annotation may require **~30–45+ human hours**, depending on uniqueness, paper availability and judging speed. Combined engineering, research and delivery workload could be **~110–140 total hours** for one person. This is a planning estimate, not measured throughput. Day 1 pilot must measure effort; if infeasible, enlist a second annotator or simplify *optional* analysis, **not fabricate annotations or hide missing evaluations**.

| Day | Focus | Mandatory output | Gate |
|---|---|---|---|
| **1** | T001–T002; human pilot T003 starts | Hardware/model/API verification, Asta OSS map, 5 UI observations | G1: S2 and OA lexical reachable; Qwen structured smoke; OA semantic status recorded |
| **2** | T003/T004, early T029 attempt | 30 primary+10–12 dev frozen, 12 O3 IDs, schema, benchmark protocol | G2: query/rubric SHA; capacity for annotation realistically estimated |
| **3** | T005–T008 | Source adapters, cache, replay, semantic gate | G3: APIs + errors reproducible offline |
| **4** | T009/T012 baseline path | B0/B1/B2 source-only working API | G4: `/v1/search` real papers + stable replay; if OA semantic fails, document B1 fallback |
| **5** | T010–T013 | Qwen parse/relevance and B3 | G5: no OOM, typed JSON + latency captured, conservative mode available |
| **6** | T014–T015 | B4 verified matrix + dev human reliability report | G6: evidence quote source match 100% fixtures; semantic accuracy measured; unsafe judge → abstain/fallback |
| **7** | T016–T017 | EAAA features, utility, stop, topic-preserving acquisitions | G7: stable decision unit tests; 1-round hard cap |
| **8** | T018–T019 | B4–B7 controls, prompts/weights frozen, evaluation manifest | G8: same initial snapshots across variants; no test-set tuning |
| **9** | T020 continued; run frozen B5 | Asta/Scholar 30-query collection complete, Our Agent runs | G9: raw order with timestamp and missingness logged |
| **10** | T021 | Primary + O3 blind pooled candidates | G10: annotator sees no source labels; candidate IDs resolved |
| **11** | T022 | Human grades first half + 12 O3 matrix underway | G11: real progress; if delayed allocate extra human effort |
| **12** | T022 completion, start T023 | Human qrels + audited subset, complete graded O3 pool | G12: unjudged-at-k known; no benchmark claims if core labels missing |
| **13** | T023–T024 | Results, CIs, cost curves, counterfactual, error analysis | G13: method effect report honest, even if negative |
| **14** | T025–T026 | Clean README, runnable packaged code, report ≤6 pages | G14: independent environment replay passes |
| **15** | T027–T028 | Real 5-minute video, release manifest, full rubric checklist | G15: deliverables complete and validated |

### 13.1 Failure cascade handling

- **OA semantic inaccessible (Day 1):** use B1 retrieval core; don't insert a different dense model on GPU. Note in O2 design and report that hosted semantic not evaluated. If available later, run a **separate** ablation, not silently mix snapshots.
- **Qwen OOM (Day 1/5):** lower `num_ctx`, batch=1, reduce generated tokens, inspect concurrent GPU consumers; if still failing, documented CPU fallback only if it works within time; do not add a second LLM by default.
- **Qwen semantic verifier poor (Day 6):** retain metadata verification; label unsupported semantic constraints UNKNOWN; EAAA decision on uncertainty still possible but **do not claim reliable semantic satisfaction**. Escalate model quality as limitation. This may make O3 inconclusive; report honestly.
- **EAAA not stable by Day 8:** implement a deterministic fixed one-round evidence-targeting baseline + generic control; evaluate that as a narrower engineering contribution. Do not claim calibrated agent or novelty.
- **Human annotation bottleneck (Days 10–12):** prioritize *30-query primary comparison* relevance labels and *12-query O3* constraint labels; drop optional deeper pooling/CPU BGE/UI. Add second human if possible; otherwise report missingness and restrict conclusions to judged subset (do not silently cherry-pick).
- **No O3 gain (Day 13):** report no gain, analyze cases where new papers were relevant or irrelevant, whether retrieval cost outweighed benefit, whether Qwen evidence failed, and contrast with prior adaptive retrieval. O3 evaluation is about **whether/how much**, not inventing positive findings.

### 13.2 Decision thresholds and review questions

- **G1 – API/Model:** Can S2 & OA lexical return source-grounded candidates? Can Qwen fit VRAM and emit typed JSON? If no, do not start algorithm work.
- **G4 – Working baseline:** Does full query return grounded top-k with duplicate IDs resolved? If no, fix baseline before adding EAAA.
- **G6 – Judge reliability:** Are negative-constraint and uncertainty errors measured against human labels, not self-graded? If no, EAAA claim is scientifically unsafe.
- **G8 – Experiments:** Are B4/B5/B6 run under same initial snapshot and measured actual provider/judging work? If no, fix before human qrels.
- **G12 – Judgment quality:** Are ground truths human-labeled and complete for scored rankings? If no, mark missing and avoid false nDCG claims.
- **G15 – Submission:** Can someone start service and replay evaluated run from checked-in docs? Are O1/O2/O3 supported by artifacts?

---

## 14. Mandatory report, demo and assessment traceability

### 14.1 Six-page report outline (references outside page limit)

| Pages | Required content |
|---|---|
| 0.5 | Problem, contributions, scope of 15-day trial |
| 1.0 | O1: direct Asta vs Google Scholar observation protocol and category-level findings |
| 0.75 | SOTA: LitSearch, SPECTER, Stage-Aware, MultiConIR, CoveR, E-SENS, Adaptive-RAG/AutoSearch; gap not overclaimed |
| 1.25 | O2: hosted retrieval, RRF, LangGraph and local Qwen, provenance + model constraints |
| 1.25 | O3: EAAA objective/action/stop, exact prior-art boundary and budget-matched controls |
| 1.0 | Human-evaluated external results + O3 ablations, CIs, quality/cost and error analysis |
| 0.25 | Limitations, AI-tool use, reproducibility |

**Do not pre-fill results tables.** Start them with `NOT RUN / PENDING HUMAN LABELS`. A report claiming no significant gain must be able to show the raw paired differences and sample size.

### 14.2 Cazoodle grading criterion → verifiable artifact

| Criterion | Pass evidence |
|---|---|
| C1.1 Fair methodology | Frozen 30-query protocol, primary identical NL query, blinding, qrels and missingness statement |
| C1.2 Understand Asta | Verified OSS/AstaBench citations + **distinct** live UI observations |
| C1.3 Insightful comparison | Category-level findings and trace-backed failure examples, not just aggregate score |
| C1.4 State of art | Literature matrix incl. newest 2026 papers + limitations and novelty boundary |
| C2.1 Design | Architecture/RRF decisions mapped to exact literature and resource constraints |
| C2.2 Working end-to-end | FastAPI+Ollama+S2/OA running, source code, tests, README, real or recorded live demo |
| C2.3 Evaluate system | Live Asta + Scholar + Our Agent on same human-judged queries |
| C3.1 Innovative idea | Prior-art matrix including Adaptive-RAG/AutoSearch and narrow EAAA testable hypothesis |
| C3.2 Implement feature | Working EAAA policy with per-constraint evidence and action logs |
| C3.3 Rigorous evidence | B4 vs B5, B5 vs shared-trigger generic B6, B7, cost+uncertainty, paired human qrels |

### 14.3 Responsible use of AI in research/code

`docs/ai_usage_log.md` required columns: `date, tool/model, user objective, prompt purpose, output adopted/rejected, human verification method, commit SHA, limitations`. Model-generated paper IDs/citations require independent source verification; model-assisted relevance labels are *predictions* and cannot replace human qrels without disclosure.

---

## 15. Verified research, OSS and official API references

All below are **starting references**, not a license to paraphrase beyond what sources support. Keep a date-checked citation ledger. Preserve venue/status distinctions; no fabricated DOI.

### 15.1 Direct scholarly-retrieval and scientific agent literature

1. [Ai2 Asta Paper Finder source](https://github.com/allenai/asta-paper-finder) — public frozen snapshot, relevant to O1/O2, NOT production equivalence.
2. [AstaBench official benchmark](https://github.com/allenai/asta-bench) and [AstaBench ICLR 2026](https://openreview.net/forum?id=M7TNf5J26u) — scientific-agent benchmark and PaperFindingBench (validation/test).
3. [LitSearch, EMNLP 2024](https://aclanthology.org/2024.emnlp-main.840/) — scholarly paper retrieval queries.
4. [SPECTER, ACL 2020](https://aclanthology.org/2020.acl-main.207/) — citation-informed embeddings.
5. [SciRepEval / SPECTER2, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.338/) — scientific paper embeddings and multi-format evaluation.
6. [BEIR](https://arxiv.org/abs/2104.08663) — heterogeneous IR evaluation (not scholarly-only).
7. [BRIGHT, ICLR 2025](https://openreview.net/forum?id=ykuc5q381b) — reasoning-intensive retrieval benchmark (not scholarly-only).
8. [Stage-Aware Query Decomposition, Findings EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.1644/) — decomposition helps rerank more reliably than initial retrieval on multi-condition queries.
9. [MultiConIR, Findings EMNLP 2025](https://aclanthology.org/2025.findings-emnlp.726/) — multi-condition relevance, monotonicity, format sensitivity.
10. [CoveR / Search for Coverage, SIGIR 2026](https://arxiv.org/abs/2605.28522) — coverage-aware retrieval.
11. [ExcluIR, AAAI 2025](https://ojs.aaai.org/index.php/AAAI/article/view/33451) — exclusionary retrieval benchmark.
12. [E-SENS, GroundLM 2026](https://aclanthology.org/2026.groundlm-1.28/) — negative constraints in retrieval.
13. [Adaptive-RAG, NAACL 2024](https://aclanthology.org/2024.naacl-long.389/) — query-complexity adaptive retrieval; closest related idea to cost-aware policy.
14. [AutoSearch, Findings ACL 2026](https://aclanthology.org/2026.findings-acl.1399/) — efficient adaptive search-depth; restrict EAAA novelty claim.
15. [Corrective Retrieval Augmented Generation / CRAG, 2024 preprint](https://arxiv.org/abs/2401.15884) — retrieval-quality assessment and corrective action.
16. [PaperQA2, 2024 preprint](https://arxiv.org/abs/2409.13740) — evidence-grounded literature QA; not primary paper finder.
17. [OpenScholar official repo](https://github.com/AkariAsai/OpenScholar) — scholarly retrieval/synthesis, reference only.
18. [STORM official repo](https://github.com/stanford-oval/storm) — research writing, **excluded** from implementation.

### 15.2 API and infrastructure documents

19. [OpenAlex semantic search](https://help.openalex.org/api/semantic-search/) — one mode per call; semantic supports a documented subset of filters, size/rate limits; docs may evolve.
20. [OpenAlex search docs](https://help.openalex.org/api/searching/) and [authentication](https://help.openalex.org/api/authentication/), [pricing](https://help.openalex.org/access/pricing/).
21. [Semantic Scholar Academic Graph API](https://www.semanticscholar.org/product/api) / [tutorial](https://www.semanticscholar.org/product/api/tutorial) — endpoints and rate limits.
22. [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) and [Qwen3 4B Q4_K_M tag](https://ollama.com/library/qwen3:4b-q4_K_M).
23. [LangGraph documentation](https://docs.langchain.com/oss/python/langgraph/overview) — constrained StateGraph and typed state.
24. [FastAPI](https://fastapi.tiangolo.com/), [Pydantic v2](https://docs.pydantic.dev/latest/), [uv](https://docs.astral.sh/uv/), [ir-measures](https://ir-measur.es/en/latest/).

**Important source discrepancy:** Some OpenAlex developer pages describe an older embedding model (GTE), while recently updated help pages report Qwen3-Embedding-0.6B. Don't freeze an unverified backend claim in code/report. The supported API behavior and live smoke are what this project relies upon.

---

## 16. Start command for autonomous coding agent

Copy this into the coding agent, attach this Markdown file and the two original user sources:

> Read `PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V3.md` in full. Treat it as your engineering and experiment contract. First perform T001–T003: verify the citations, hardware, local Qwen JSON behavior, live scholarly APIs and baseline evaluation protocol; do not assume model/API features work. Then execute P0 tasks in dependency order. For every task, implement the named files, run the named offline/unit tests, make an evidence-bearing entry in `docs/progress.md`, and commit working changes. Do not fork Ai2 Asta. Do not scrape Google Scholar or generate human qrels. Keep all provider responses and LLM judgments verifiably grounded and reproducible. Freeze test dataset/prompts/config before final runs. Compare EAAA vs a no-expansion and an actual-work-matched generic expansion control using one local Qwen model. If a gate fails, follow §13's fallback; document the failure without inventing results. Start with T001 and T002, and show their test outputs before T004.

### Final done definition

The coding agent may say **ENGINEERING COMPLETE** only after code, tests, README and replay are verified. It may say **RESEARCH SUBMISSION COMPLETE** only after actual human Asta/Scholar observations, human qrels, measured O1/O2/O3 results, six-page report and five-minute video exist. **Never conflate these completion states.**
