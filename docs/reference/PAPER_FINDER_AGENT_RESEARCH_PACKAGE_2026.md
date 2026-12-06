# Paper Finder Agent — Research Package 2026

> Stage: academic pipeline Stage 1 (research synthesis)
> Date: 2026-11-24
> Scope: requirements interpretation, live-system observation, SOTA audit, novelty boundary, methodology blueprint, and annotated bibliography
> Source of truth for implementation: `PAPER_FINDER_AGENT_IMPLEMENTATION_PLAN_V5_RESEARCH_GROUNDED.md`

## 1. Executive verdict

The assignment explicitly requires novelty. O3 is not merely bonus credit: C3.1 asks for a real need, a new and original idea, and a capability clearly beyond prior work. The submission must implement the feature and convincingly measure whether and how much it helps.

The current V3/V4 direction is not safe as the headline novelty. Live Asta already performs structured constraint interpretation, multi-round search, query refinement, citation following, reranking, per-paper criteria display, evidence snippets, and a qualified “no papers found” conclusion. Recent work also covers adaptive academic search (PaperScout), evidence-coverage stopping (HALT), constraint tables as search state (Table-as-Search), fine-grained paper indexing (PaperRegister), and negative-constraint reranking (E-SENS/ExcluIR). Therefore:

- **NO-GO as headline:** generic evidence-aware adaptive acquisition (EAAA), generic constraint cards, generic stopping, or paraphrase-stability routing.
- **GO as engineering baseline:** multi-source retrieval, typed constraints, SAT/VIOL/UNKNOWN evidence states, resource-bounded search, and explicit abstention.
- **Best O3 candidate:** **REFINE — Refutation-First Inspection for Negative-Constraint Evidence**. REFINE treats exclusions asymmetrically: it actively searches top-candidate full text for disqualifying evidence, records exact locators, and never upgrades “no evidence found” to satisfaction. It then decides whether the remaining uncertainty is best addressed by reading deeper or searching wider.

This is a deliberately narrow system contribution. The report must not claim that REFINE invents negative-constraint retrieval, evidence verification, full-text search, or adaptive retrieval. Its defensible contribution is the task-specific combination and evaluation of **refutation-first, full-text, paper-level exclusion verification with typed abstention and auditable locators**.

## 2. Requirements brief

### 2.1 Required outcomes

1. **O1 — Observe and compare:** directly observe Asta Find Papers, compare it fairly with Google Scholar, and place both within current research.
2. **O2 — Design and implement:** build a runnable LLM-based agent service using an agentic framework and public scholarly APIs; evaluate it against live Asta and Scholar.
3. **O3 — Innovate:** identify a real unmet need, implement a feature clearly beyond the observed system and nearest prior work, and quantify its effect.

Required deliverables are a report of at most six pages plus references, runnable code with instructions, and a five-minute demo, within 10–15 days.

### 2.2 Primary research questions

**RQ1 (external effectiveness).** How well do Asta, Google Scholar, and a reproducible public-API/local-LLM agent satisfy natural-language scholarly information needs across simple, navigational, metadata, compositional, and exclusion-constrained queries?

**RQ2 (negative constraints).** For exclusion-constrained scholarly search, how often do systems return top-ranked papers that violate at least one hard exclusion?

**RQ3 (O3 causal question).** At matched full-text, LLM-token, and provider-call budgets, does refutation-first inspection reduce false acceptance of exclusion-violating papers compared with abstract-only verification and generic full-text inspection, without destroying topical utility?

### 2.3 Falsifiable hypotheses

- H1: the proposed agent is competitive with live systems on topical nDCG@10 and Precision@5, but not necessarily on every query class.
- H2: exclusion-constrained queries produce materially more top-rank violations than ordinary semantic queries.
- H3: REFINE lowers `FalseAccept@5` and raises `ViolationRecall@5` relative to both controls at matched work.
- H4: REFINE increases abstention/UNKNOWN in some cases; this is acceptable only if human-audited false satisfaction decreases and `UsefulVerified@5` does not collapse.

Null or negative results remain valid if the protocol was frozen and followed.

## 3. Live pilot: Asta versus Google Scholar

### 3.1 Pilot query

> Papers since 2022 on graph neural networks for ranking scientific papers, excluding methods that use citation-network edges.

The query was chosen because it combines a date constraint, a topic/task requirement, a method requirement, and a hard negative constraint.

### 3.2 Observed Asta behavior (2026-11-24, Asia/Saigon)

Asta ran for 4m12s and returned a qualified negative conclusion: no papers were found that met all criteria. Its trace showed:

- year interpretation as 2022–2026;
- explicit decomposition into paper-ranking/GNN/non-citation requirements;
- keyword and semantic searches, reranking, citation expansion, a refined intent, and a deeper second-stage search;
- LLM-suggested papers followed by Semantic Scholar existence checks;
- 40 visible candidate papers, including near-misses;
- per-paper relevance scores and explanations;
- the three criteria displayed for every paper, with “Show Evidence” excerpts from the abstract or paper passages;
- a final confidence statement, terminology/venue caveat, and time-limit disclosure.

Example: the top result explicitly stated that it used citation and textual-similarity graphs, so it failed the exclusion. Asta exposed evidence excerpts supporting that assessment.

**Implication:** Asta is already an iterative, constraint-aware, evidence-exposing agent in the observed product. The public repository must not be treated as a complete specification of the live product. EAAA, generic evidence cards, and “find no result” abstention are not clearly beyond it.

### 3.3 Observed Google Scholar behavior

The identical natural-language query produced approximately 5,560 results in about 0.45 seconds. The first page included several clearly citation-network-based papers despite the exclusion, such as “Temporal Graph Neural Network-Powered Paper Recommendation on Dynamic Citation Networks.” Scholar provided titles, snippets, dates, citation counts, related-article links, and PDF links, but did not decompose or visibly enforce the exclusion and did not explain per-condition satisfaction.

**Pilot-only finding:** Scholar was far faster and broad, while Asta made the query logic and near-miss rationale much more legible. One query cannot support a general superiority claim; the frozen 20-query protocol is required.

### 3.4 Non-obvious product gap after the pilot

Asta’s evidence presentation is useful, but the pilot did not expose all of the following as a single auditable contract:

1. a typed state for every paper × constraint (`SUPPORTED`, `VIOLATED`, `UNKNOWN`);
2. a distinct state for “explicitly excluded by the paper” versus “no violation found”;
3. an exact full-text locator and source depth for each judgment;
4. an asymmetric falsification step dedicated to finding disqualifying evidence;
5. a resource-matched evaluation of false acceptance caused by negative constraints.

REFINE targets this bounded gap. Further Asta pilots must verify that the gap persists before the final novelty wording is frozen.

## 4. SOTA synthesis and novelty boundary

### 4.1 Academic paper-search agents

- **PaSa (ACL 2025)** learns an agent that searches, reads, follows references, and selects papers. It establishes that multi-step scholarly search can outperform Google-based baselines on a realistic query benchmark.
- **PaperScout (Findings EMNLP 2026)** dynamically decides whether, when, and how to search and expand, using process-aware sequence-level policy optimization. It invalidates claims that adaptive scholarly-search control is itself new.
- **PaperRegister (ACL 2026)** indexes papers hierarchically for fine-grained queries beyond abstracts. It motivates full-text/fine-grained evidence but prevents a claim that full-text paper search is new.
- **PaperQA2/OpenScholar** demonstrate strong open scholarly QA/retrieval pipelines and should be used as design references, not copied wholesale into the 15-day build.

### 4.2 Search control and structured state

- **HALT (Findings EMNLP 2026)** stops only when accumulated evidence covers expected claims and can abstain when coverage cannot be verified. Evidence-coverage stopping is therefore prior art.
- **Table-as-Search (Findings ACL 2026)** represents candidates as rows and constraints/information needs as columns; empty cells drive future search. A constraint matrix as a search plan is prior art.
- **Adaptive-RAG, AutoSearch, and related work** cover conditional retrieval depth and accuracy–cost control. A “search more only when uncertain” controller is not novel by itself.

### 4.3 Complex and negative constraints

- **MultiConIR (Findings EMNLP 2025)** shows severe degradation as query complexity increases, including sensitivity to condition placement and query style.
- **ExcluIR (AAAI 2025)** establishes retrieval with explicit exclusions as a benchmark problem.
- **NS-IR (Findings ACL 2025)** uses first-order-logic alignment and connective constraints to rerank negative-constraint queries. Logical consistency for negation is therefore prior art.
- **E-SENS (GroundLM 2026)** extracts a trap query for the excluded concept and subtracts its similarity, exposing a recall–violation trade-off. Negative-sensitive reranking is prior art.

Fact-checking systems such as **FIRE (Findings NAACL 2025)** already combine iterative evidence retrieval and verification. REFINE therefore cannot claim to invent refutation or iterative verification in general; it must remain scoped to exclusion-constrained paper finding and its paper-level audit contract.

### 4.4 Robustness

- **Paraphrase-Induced Retrieval Instability (UncertaiNLP 2026)** measures large changes under meaning-preserving paraphrases and finds that stability is more useful as a routing signal than as an adaptive weighting mechanism. Paraphrase-consensus routing is therefore not a safe headline novelty.

### 4.5 Remaining candidate gap

The audited works address retrieval, adaptive control, structured state, or negative-sensitive scoring. The proposed REFINE feature instead tests a paper-level verification contract:

> For every exclusion, actively attempt to refute each top candidate using accessible full text; return a located violation, an explicit author-stated exclusion, or UNKNOWN. Never treat lack of a hit as satisfaction.

This gap is a **candidate novelty**, not an unconditional “first” claim. The final report must include a closest-prior-art table and restrict its claim to the exact implemented/evaluated behavior.

## 5. REFINE method blueprint

### 5.1 Constraint logic

Parse the original query into:

- topical intent;
- deterministic metadata constraints (year, venue, author, language, document type);
- positive semantic constraints;
- negative/exclusion predicates.

Preserve the original query unchanged for initial retrieval. Decomposition is used for verification and optional follow-up, not as a replacement retrieval query.

### 5.2 Per-paper states

For positive constraints:

- `SUPPORTED`: direct metadata or located textual support;
- `CONTRADICTED`: direct contradiction;
- `UNKNOWN`: missing, conflicting, or insufficient evidence.

For exclusion predicates:

- `VIOLATED`: located evidence that the forbidden property is used/present;
- `EXPLICITLY_EXCLUDED`: located author statement that the forbidden property is not used/present;
- `NO_VIOLATION_FOUND`: inspection found no disqualifying passage, but this maps to final `UNKNOWN`, not satisfaction;
- `UNREADABLE`: full text unavailable or unparsable, also final `UNKNOWN`.

Every non-deterministic state stores source depth (`metadata`, `abstract`, `full_text`), section/page or TEI path, quoted span, retrieval query, and model/prompt digest.

### 5.3 Refutation-first inspection

For each top candidate and exclusion predicate:

1. build a compact disqualifier query from the forbidden concept plus domain-preserving synonyms;
2. retrieve a bounded set of passages from accessible open full text;
3. judge whether any passage entails that the paper uses/contains the forbidden property;
4. prioritize a single decisive violation over broad supportive evidence;
5. if no decisive evidence exists, return UNKNOWN rather than infer satisfaction from silence.

The model is a verifier, not a source. A judgment without a retrievable span cannot be `VIOLATED` or `EXPLICITLY_EXCLUDED`.

### 5.4 Breadth-versus-depth action

- `READ_DEEPER` when top candidates are topically strong but exclusions remain unknown and open full text exists.
- `SEARCH_WIDER` when the current pool is topically weak or dominated by confirmed violations.
- `STOP_VERIFIED` when enough top results have supported positives and no confirmed exclusions, with uncertainty shown.
- `ABSTAIN_UNRESOLVED` when remaining uncertainty cannot be resolved within budget.

Only one extra action round is allowed in the primary experiment.

### 5.5 What is actually novel

The new claim is not the controller, constraint table, negative reranking, or evidence snippets individually. The candidate contribution is:

1. asymmetric paper-level falsification for exclusions;
2. a typed distinction between direct violation, explicit exclusion, no violation found, and unreadable evidence;
3. exact full-text audit trails;
4. a causal, resource-matched evaluation centered on false acceptance rather than only topical relevance.

## 6. Evaluation blueprint

### 6.1 Frozen query sets

- Development: 10–12 queries.
- Primary external test: 20 queries — 4 simple semantic, 3 navigational, 3 metadata, 4 compositional, 4 negative, 2 emerging/cross-disciplinary.
- O3 subset: 8 exclusion-heavy queries. If fewer than 8 valid negative queries are available, use 6 and explicitly lower the strength of inference.
- At least 10 primary needs should be supplied by researchers who did not implement the feature.
- On 5–8 hard queries, collect a small pre-search reference set from a domain researcher.

### 6.2 External systems

- Asta Find Papers, observed live.
- Google Scholar Arm A: identical natural-language query.
- Google Scholar Arm B: pre-registered keyword reformulation, reported separately.
- Proposed agent treatment selected before final test.

Collect within the same day or ±2 hours when practical; randomize order; record exact query, timestamp, locale, profile, sort, error, result rank, URL/identifier, and screenshot/trace.

### 6.3 O3 variants

- `B4-ABS`: evidence-aware ranking using metadata + abstract only; no extra action.
- `B5-GENERIC`: matched-budget generic full-text passage inspection.
- `R0-REFINE`: refutation-first full-text inspection, same candidate count, document-read count, passage cap, LLM-judgment count, and token ceiling as B5.
- `H0-HALT`: evidence-coverage stopping on the same initial snapshot; nearest-prior diagnostic.
- `E0-ESENS`: optional E-SENS-style negative reranking diagnostic if implementable without risking P0.

Primary causal tests are `R0 vs B4` and `R0 vs B5`. H0/E0 locate the contribution relative to nearest ideas but need not expand the full human pool.

### 6.4 Human judgments

Blind system and rank. Separate:

1. topical relevance 0–3;
2. each positive constraint: supported/contradicted/unknown;
3. each exclusion: violated/explicitly excluded/no violation found/unreadable;
4. evidence locator validity.

Use two annotators for all O3 items and a stratified 25% of the main pool, then adjudicate. Report weighted kappa for relevance and agreement plus kappa/PABAK where appropriate for constraints. A single annotator’s repeat labels are self-consistency, not inter-annotator agreement.

### 6.5 Metrics

External effectiveness:

- nDCG@10, Precision@5, QuerySuccess@5;
- MRR on navigational queries;
- known-item coverage on the expert subset;
- judged@k and optimistic/pessimistic bounds for missing labels.

REFINE-specific:

- `FalseAccept@5`: fraction of returned-as-acceptable top-5 papers with a human-confirmed exclusion violation;
- `ViolationRecall@5`: fraction of human-confirmed violations flagged by the system;
- `UnsupportedSatisfactionRate`: fraction of satisfaction-like outputs lacking valid support;
- `LocatorPrecision`: fraction of cited spans that truly support the assigned state;
- `UsefulVerified@5`: topically relevant top-5 papers with supported positives and no confirmed violation, with UNKNOWN reported separately;
- abstention/UNKNOWN rate;
- additional provider calls, full texts read, unique candidates judged, tokens, credits, cold/warm latency.

Analyze paired query-level differences, win/tie/loss, paired bootstrap intervals, and exact paired permutation/sign tests. With eight O3 queries there are only 256 sign assignments; results are exploratory. Use Holm correction if multiple confirmatory metrics are tested.

## 7. Recommended open-source stack

### 7.1 P0

- Python 3.11 target, `uv`, FastAPI, Pydantic, Uvicorn, HTTPX, Tenacity.
- Typed plain functions first; a thin LangGraph state graph only after the baseline works.
- Semantic Scholar relevance search + OpenAlex lexical search; RRF fusion.
- Gate OpenAlex lexical rerank and semantic search on Day 1.
- OpenAlex TEI/XML full text for open-access top candidates; never bypass paywalls. Semantic Scholar open-access links may be used as fallback.
- SQLite metadata/cache plus immutable JSON/JSONL raw snapshots and SHA-256 manifests.
- Local model gate on the available 6 GB RTX 4050: `qwen3.5:4b` versus `qwen3:4b-instruct-2507-q4_K_M`, one loaded model at a time.

### 7.2 P1 only after P0

- Qwen3-Reranker-0.6B or BGE-reranker-v2-m3.
- E-SENS diagnostic.
- arXiv adapter/citation expansion only if measured recall gaps justify them.
- AstaBench/PaperFindingBench validation if access and licenses are clear.

Do not add a vector database, full local corpus, UI, multi-model ensemble, or large framework fork before the frozen evaluation works.

## 8. Environment feasibility audit

Observed on 2026-11-24:

- GPU: NVIDIA GeForce RTX 4050 Laptop GPU, 6,141 MiB VRAM.
- `uv`: 0.12.1.
- system Python: 3.10.11; create a project-managed Python 3.11 environment.
- Ollama command was not available in PATH; installation/model download is a Day-1 gate, not an assumption.
- The folder is not currently a Git repository; initialize version control before freeze/replay artifacts are generated.

## 9. Annotated bibliography

1. **He et al. (2025), PaSa.** Academic search agent that searches, reads, and selects papers; key baseline for agentic paper discovery. https://aclanthology.org/2025.acl-long.572/
2. **Pan et al. (2026), PaperScout.** Dynamic search/expand decisions for academic paper search; closest challenge to generic adaptive-acquisition novelty. https://aclanthology.org/2026.findings-emnlp.1743/
3. **Roh & Han (2026), HALT.** Evidence-coverage stopping and abstention; closest stopping baseline. https://aclanthology.org/2026.findings-emnlp.343/
4. **Lan et al. (2026), Table-as-Search.** Candidate × constraint tables as external state/search plan; closest structured-state overlap. https://aclanthology.org/2026.findings-acl.743/
5. **Li et al. (2026), PaperRegister.** Hierarchical full/fine-grained paper indexing; motivates deeper evidence while limiting novelty claims. https://aclanthology.org/2026.acl-long.798/
6. **Lu et al. (2025), MultiConIR.** Benchmark evidence that retrievers degrade on multi-condition needs and query-format changes. https://aclanthology.org/2025.findings-emnlp.726/
7. **Kim et al. (2026), E-SENS.** Trap-query penalization for negative constraints; mandatory nearest prior art for REFINE. https://aclanthology.org/2026.groundlm-1.28/
8. **Xu et al. (2025), NS-IR.** First-order-logic reranking for negative-constraint queries; rules out broad “logical negation retrieval” claims. https://aclanthology.org/2025.findings-acl.92/
9. **Xie et al. (2025), FIRE.** Iterative retrieval and verification for fact-checking; rules out broad “iterative refutation” claims. https://aclanthology.org/2025.findings-naacl.158/
10. **Mandiga et al. (2026), Paraphrase-Induced Retrieval Instability.** Shows persistent instability and limited value of adaptive weights; stability can be a diagnostic, not the headline feature. https://aclanthology.org/2026.uncertainlp-main.34/
11. **OpenAlex semantic search documentation.** Qwen3-Embedding-0.6B, 1,024 dimensions, up to 2,000 input characters, 50 results, one request/second, and 17 compatible filters as of 2026-11-03. https://help.openalex.org/api/semantic-search/
12. **OpenAlex full-text documentation.** Cached OA PDF and TEI XML for more than 60 million works; enables bounded, legal full-text inspection. https://help.openalex.org/access/fulltext/
13. **Semantic Scholar Academic Graph API.** Public scholarly metadata/search and OA links; use official limits and caching. https://www.semanticscholar.org/product/api
14. **Asta Paper Finder public repository.** Useful design reference but not evidence of production equivalence. https://github.com/allenai/asta-paper-finder

## 10. Research integrity rules

- Distinguish direct observation, official documentation, paper claims, and our inference.
- Do not claim novelty from absence in a small literature search.
- Do not infer Asta production internals from the public repository.
- Do not label negative constraints satisfied from missing keywords.
- Do not synthesize paper records, identifiers, quotes, or metrics.
- Freeze test queries, prompts, model digest, source snapshots, rules, and analysis before final runs.
- Report null findings, unjudged items, outages, CAPTCHAs, and deviations.
- Disclose how AI assisted research, coding, and writing, and which decisions/labels were human-controlled.

## 11. Stage-1 decision

Proceed to implementation only with the V5 scope. V3 and V4 remain useful audit history but are superseded for novelty, live-Asta capability assumptions, full-text strategy, and O3 evaluation.

