# Paper Finder Agent - Optimized Execution Plan V4

> Status: research-audited implementation specification
> Date: 2026-11-24
> Replaces: V3 for scope, novelty claims, evaluation protocol, and schedule
> Preserves: V3 schemas, provider contracts, provenance, replay, safety, and test philosophy unless overridden below

## 1. Executive decision

Proceed with a reduced, evidence-first implementation. The primary deliverable is a working scholarly paper search service and a defensible evaluation, not a maximal platform.

V4 makes five binding corrections:

1. Narrow the O3 claim. EAAA is a scholarly-search-specific system contribution, not a new general adaptive-retrieval paradigm.
2. Add HALT-like evidence-coverage stopping as nearest prior art and as an internal baseline/ablation.
3. Reduce evaluation from 30 primary / 12 O3 queries to 20 primary / 8 O3 queries for the 15-day plan.
4. Separate topical relevance from hard-constraint satisfaction during annotation.
5. Concentrate causal evaluation on B4/B5/B6 and treat the remaining variants as diagnostics.

GO is conditional on Day-2 capacity gates. If either the local verifier or human-evaluation capacity fails, invoke the declared fallback rather than weakening the evidence standard.

## 2. Requirements interpretation

The task has three co-equal objectives:

- O1: observe live Asta Find Papers, compare it fairly with Google Scholar, and position both in the literature.
- O2: implement a reproducible LLM-based agent service using public scholarly APIs and evaluate it against the live systems.
- O3: implement a capability clearly beyond the observed baseline and show whether, and by how much, it helps.

A plan, architecture, or plausible novelty story does not satisfy the task. Completion requires live observations, runnable code, human judgments, measured results, a report of at most six pages excluding references, and a five-minute demo.

## 3. Research question and contribution

### 3.1 Primary research question

Can a resource-bounded paper-finding agent using public scholarly APIs and a local LLM retrieve papers for natural-language research needs as effectively as live Asta Find Papers and Google Scholar, especially when the need contains multiple or negative constraints?

### 3.2 O3 research question

For constrained scholarly-paper search, does a bounded controller that uses per-paper, per-constraint evidence states to target one additional retrieval round improve verified constraint satisfaction over no acquisition and over a generic resource-matched follow-up?

### 3.3 Safe contribution claim

Use the following claim unless the final evidence requires a narrower statement:

> We implement and evaluate a task-specific evidence-aware acquisition controller for constrained scholarly paper search. The controller maps per-paper, per-constraint SAT/VIOL/UNK evidence states and observed retrieval costs to a bounded, constraint-targeted follow-up action. We treat it as a scholarly-search-specific synthesis of prior work on evidence-coverage stopping, adaptive retrieval, multi-condition verification, and negative-constraint retrieval, rather than a new general adaptive-retrieval paradigm.

Do not use claims such as "first evidence-aware retriever", "first verification-aware stopping policy", "novel cost-aware adaptive retrieval", "first negation-aware paper finder", "calibrated", or "expected value of information" unless directly demonstrated.

### 3.4 Nearest prior art that must be addressed

- Asta Paper Finder: structured query analysis, execution planning, multi-step workflows, and LLM relevance judgments. The public snapshot is not the live product.
- HALT (2026): evidence-coverage stopping and abstention. This is the closest overlap with EAAA stopping.
- AutoSearch and Adaptive-RAG: adaptive search depth and accuracy-cost trade-offs.
- LLM-Independent Adaptive RAG: deterministic/external-feature retrieval decisions.
- Stage-Aware Query Decomposition: preserve the original query in retrieval and use decomposition at later stages.
- MultiConIR: multi-condition retrieval.
- E-SENS and ExcluIR: negative constraints and exclusion-sensitive retrieval.

The report must distinguish verified facts from inference and must not infer Asta-live internals from its OSS repository.

## 4. Minimal system

### 4.1 Required path

```text
POST /v1/search
  -> parse query and typed constraints
  -> retrieve original full query from Semantic Scholar and OpenAlex lexical
  -> optionally add OpenAlex semantic if the Day-1 gate passes
  -> normalize, conservative deduplication, RRF
  -> local Qwen relevance judgment
  -> metadata checks plus SAT/VIOL/UNK evidence verification
  -> EAAA decision: stop or perform one targeted retrieval round
  -> finalize ranking, evidence, unresolved constraints, warnings, and trace
```

Required endpoints are `/v1/search` and `/health`. A UI, vector database, citation graph expansion, arXiv adapter, BGE reranker, and additional API endpoints are outside P0.

### 4.2 Framework rule

Implement the end-to-end pipeline as typed plain functions first. Add a thin LangGraph wrapper only after the source-only baseline and LLM path pass end-to-end tests. Framework integration must not block the working service.

### 4.3 Required fallbacks

- Semantic Scholar unavailable: run OpenAlex-only with a visible degraded flag.
- OpenAlex unavailable: run Semantic-Scholar-only with a visible degraded flag.
- OpenAlex semantic gate fails on Day 1: remove it from the frozen experiment; do not reintroduce it late.
- Qwen unavailable: return source-only ranking with visible degraded status.
- Qwen semantic verifier fails the human reliability gate: restrict primary O3 to deterministic metadata constraints or report the semantic EAAA experiment as inconclusive/human-oracle analysis.
- All providers unavailable and no replay snapshot exists: return HTTP 503; never invent papers.

## 5. O3 controller and controls

### 5.1 Evidence state

For every paper and hard constraint, produce exactly one state:

- SAT: supported by deterministic metadata or a source span plus judged entailment.
- VIOL: contradicted by deterministic metadata or a source span plus judged contradiction.
- UNK: evidence is missing, conflicting, or insufficient.

Absence of a keyword is never proof of satisfying a negative constraint.

### 5.2 Acquisition behavior

- Keep the full original query in initial retrieval.
- Select at most one unresolved constraint.
- Generate at most two topic-preserving follow-up queries.
- Perform at most one acquisition round.
- Judge only new unique papers.
- Stop when evidence is already sufficient, utility is below the frozen threshold, or budget is exhausted.

### 5.3 Final internal variants

| ID | Purpose | Final-test role |
|---|---|---|
| B0 | Semantic Scholar only | Dev diagnostic |
| B1 | S2 + OpenAlex lexical + RRF | Dev diagnostic |
| B2 | B1 + OpenAlex semantic, if gated | Dev diagnostic |
| B3 | B2 + Qwen relevance | Dev diagnostic |
| B4 | Evidence-aware ranking, no extra retrieval | O3 primary control |
| B5 | B4 + EAAA targeted acquisition | O3 treatment and external system |
| B6 | B4 + generic matched-work follow-up on B5 trigger set | O3 targeting control |
| H0 | HALT-like evidence-coverage trigger without cost/yield/constraint selection | Nearest-prior-art ablation |
| B7 | Exact policy ablation with `w_unknown=0` and all other settings fixed | Offline/qualitative; no mandatory human pool |

Primary causal comparisons:

1. B4 vs B5: benefit and cost of adaptive acquisition.
2. B5 vs B6: benefit of targeted rather than generic extra search.
3. B5 vs H0: benefit, if any, of cost/yield/constraint-selection features beyond evidence-coverage stopping.

B5/B6 must share the initial snapshot and trigger set. They receive equal provider-call counts, the same cap `m` on unique new candidates sent to the judge, equal paper-judgment counts, and equal token ceilings. Report exposure mismatch when a provider returns too few unique candidates.

## 6. Evaluation protocol

### 6.1 Frozen datasets

Use 10-12 development queries and 20 primary test queries with no near duplicates.

Primary test distribution:

| Category | Count |
|---|---:|
| Simple semantic | 4 |
| Navigational | 3 |
| Metadata | 3 |
| Compositional | 4 |
| Negative/exclusion | 4 |
| Emerging or cross-disciplinary | 2 |
| Total | 20 |

Preselect 8 O3 queries before final runs: 4 compositional and 4 negative. At least 10 primary queries should come from real information needs supplied by researchers who did not implement EAAA. Lock intent and hard constraints before viewing system results.

On 5-8 hard queries, ask a researcher to provide a small reference-paper set before viewing system output. Treat it as known-item coverage, not exhaustive ground truth.

### 6.2 External comparison

Run Asta, Google Scholar, and B5 for each query in the same day or a short collection window. Randomize system order and record timestamp, timezone, locale, browser profile, sort mode, exact query, errors, and result provenance.

Use two separate arms:

- Arm A - user-facing: identical natural-language query in all three systems.
- Arm B - equal-effort Scholar sensitivity: a pre-registered keyword reformulation for Google Scholar. Report separately; never mix the arms into one win/loss table.

Define in advance how to record CAPTCHA, outage, timeout, fewer than ten results, duplicate results, and missing metadata. Do not replace failed queries ad hoc.

### 6.3 Pooling

- Primary pool: union top-10 from Asta, Scholar, and B5 over 20 queries; at most 600 pre-dedup query-paper records.
- O3 extension: union top-5 from B4, B6, and H0 over 8 O3 queries. B5 papers are already in the primary pool. B7 does not expand the mandatory human pool.
- Canonicalize by DOI/S2/OpenAlex identifiers and conservative title matching.
- Hide source system and rank from annotators.
- Build one canonical judging record per paper: title, abstract, authors, year, venue, and identifier. Do not judge different system snippets.

### 6.4 Annotation axes

Keep the following independent:

1. Topical relevance, graded 0-3 without considering hard-constraint satisfaction.
2. Each hard constraint, labeled SAT/VIOL/UNK with a source field or text span.

This prevents double-counting the effect of constraint-aware ranking.

Use two independent annotators for all O3 items and at least a stratified 25% sample of the primary pool. Adjudicate disagreements. Report weighted kappa for relevance, and agreement plus kappa/PABAK for appropriate constraint projections. If only one annotator is available, explicitly downgrade the evidence and call repeat labeling self-consistency, not inter-annotator agreement.

### 6.5 Metrics

External system-level metrics:

- nDCG@10 on topical relevance
- Precision@5 with relevant defined as topical grade >=2
- query success rate: at least one grade >=2 in top 5
- MRR for predeclared navigational targets
- known-item coverage on the expert reference subset

O3 metrics:

- AnyVerified@5
- VerifiedHardConstraint@5
- NegativeViolation@5
- UNK@5 and abstention rate
- acquisition yield per extra provider call
- new relevant papers per newly judged candidate
- quality delta per 1,000 LLM tokens
- cold/warm latency and actual provider credits

Report judged@k. If judgments remain missing, provide optimistic and pessimistic bounds rather than silently assigning zero.

Use paired query-level effect distributions, paired dots/lines, bootstrap confidence intervals, and exact paired permutation when appropriate. With eight O3 queries, results are exploratory; do not make strong subgroup or significance claims. Bootstrap does not increase the effective sample size.

### 6.6 Temporal and inference variability

Freeze provider snapshots in the same collection window as the live comparison. Final internal metrics use replay to remove provider drift. Cache final Qwen judgments by query, paper, prompt, config, and model digest. On dev, repeat a small sample three times to quantify model variability; do not claim temperature zero is deterministic.

## 7. Human reliability gate

Before freezing EAAA:

1. Sample 40-60 dev paper-constraint pairs stratified by positive, negative, metadata, and semantic constraints.
2. Obtain blind human labels.
3. Measure Qwen confusion, SAT precision, VIOL precision, UNK behavior, and evidence-span validity.
4. Record a failure taxonomy.
5. Make an explicit decision:
   - GO: semantic evidence states are reliable enough for exploratory O3.
   - NARROW: use deterministic metadata constraints as the confirmatory O3 surface.
   - NO-GO: omit semantic EAAA claims and report the verifier limitation.

Structured JSON validity is not semantic reliability.

## 8. Reproducibility

Retain the V3 requirements for raw HTTP snapshots, redacted request signatures, code SHA, config and prompt hashes, Ollama model digest, candidate lists, cached judgments, timestamps, provider versions, and offline replay.

Freeze test query IDs, rubric, prompts, model digest, ranking rules, EAAA/H0 thresholds, and analysis code before final tests. Any post-freeze change creates a new version and a deviation log.

## 9. Critical path and schedule

### Days 1-2: evidence and gates

- Verify exact API contracts, credentials, quotas, Qwen tag, VRAM, structured output, and latency.
- Observe 5-8 pilot queries in live Asta and Scholar.
- Add HALT and other nearest prior art to the novelty matrix.
- Freeze 20 primary queries, 8 O3 queries, rubric, collection arms, and error handling.
- Measure annotation speed on a pilot and commit to a staffing/capacity plan.

Day-2 capacity gate: proceed only if the team can complete the frozen annotation plan. Otherwise switch to the 10-day scope: 15 primary queries, 6 O3 queries, no B7 and no OpenAlex semantic.

### Days 3-4: deterministic baseline

- Implement provider clients, retry/rate limiting, raw snapshots, cache, normalization, conservative dedup, RRF, and replay.
- Implement a source-only `/v1/search` and `/health` as typed plain functions.
- Required result: B0/B1 end-to-end and replayable.

### Days 5-6: local LLM and evidence

- Implement Qwen client, query parsing, relevance grading, deterministic metadata checks, evidence verification, and human reliability gate.
- Integrate the thin graph only after the plain-function path works.
- Required result: B3/B4 end-to-end or a documented narrowed fallback.

### Days 7-8: O3 and freeze

- Implement EAAA B5, generic B6, HALT-like H0, and offline B7.
- Match actual work, log every decision feature, and test bounded stopping.
- Freeze prompts, configs, variants, analysis, and model/provider artifacts.

### Days 1-10: external collection in parallel

- Collect Asta and Scholar results using the frozen protocol.
- Run B5 snapshots in the same time windows.

### Days 9-12: pooling and annotation

- Canonicalize and blind the primary and O3 pools.
- Complete topical relevance and constraint labels.
- Run duplicate annotation, agreement calculations, and adjudication.

### Days 12-13: analysis

- Compute system-level metrics, internal causal comparisons, resource use, uncertainty bounds, and error taxonomy.
- Re-run novelty audit and narrow claims to observed evidence.

### Days 14-15: delivery

- Produce the <=6-page report plus references.
- Verify clean installation, live and replay commands, and release manifest.
- Record the five-minute demo using actual traces and results.

## 10. Effort budget

Target 95-115 total hours for the 15-day scope, including approximately 15-20 hours of annotation. This is already aggressive and requires external collection to run in parallel with implementation.

The V3 task estimates sum to approximately 139-165 hours, with human-tagged work alone around 50-76 hours. V4 removes or reduces optional component experiments, B7 human evaluation, full-size query pools, and framework-first implementation.

## 11. Acceptance criteria

The submission is complete only when all of the following are true:

- At least 20 frozen queries have documented Asta, Scholar, and B5 outcomes or explicit error records.
- The service runs end to end and returns verifiable real papers with provenance.
- Offline replay reproduces the deterministic ranked IDs for frozen artifacts.
- Human topical relevance labels cover the evaluated top ranks, with missingness reported.
- All eight O3 queries have adjudicated constraint labels or explicit missingness.
- B4/B5/B6/H0 comparisons report both quality and actual work.
- Claims about Asta live rely only on observed or officially documented behavior.
- The final novelty claim matches the closest-prior-art audit and actual result.
- Negative or null O3 results are reported rather than hidden.
- The report is at most six pages excluding references, and the demo is five minutes.

## 12. Stop conditions

Stop and narrow rather than fabricate when:

- provider access is unavailable and no replay evidence exists;
- Qwen evidence judgments fail the human reliability gate;
- the human pool cannot be completed by the Day-2 capacity estimate;
- live Asta/Scholar collection cannot be completed under the frozen protocol;
- the nearest-prior-art comparison invalidates the intended novelty wording.

An honest negative result with a reproducible system is a valid research outcome. An incomplete or selectively judged result is not.

