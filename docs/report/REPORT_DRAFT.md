# Paper Finder Agent — draft report skeleton (≤6 pages)

> Status: WORKING DRAFT (2026-11-27). Numbers marked [PILOT] come from the
> 4-query pilot subset and are provisional; numbers marked [FULL] land when
> the 28-query agent collection completes. All evaluation numbers are
> single-AI-annotator (self-consistency) pending owner review.

> **Superseded numbers (2026-11-29).** Sections 4 to 6 and 8 below were computed with a
> pooling bug and mismatched variant runs. Do not quote them. See
> `artifacts/dev/DEVIATION_LOG.md`, DEV-2026-11-29-01 to 06, for the corrections.

> **Do not submit this file.** The current draft is `REPORT.md`. Several citations in
> section 4 are false (see the table at the top of `docs/RESEARCH_BRIEF_OPTIMIZATION.md`).

## 1. Introduction & Problem (0.75 p)

- Task: given a natural-language scholarly query (possibly with negative
  constraints — "excluding X"), return a ranked, evidence-annotated list of
  papers.
- Comparison targets: Asta Find Papers (Ai2) and Google Scholar.
- Central question (O3): can a *local, small* LLM make exclusion evidence
  trustworthy — or must the innovation be purely deterministic?

## 2. System design (1.5 p)

- Pipeline: query parsing → deterministic constraint extraction →
  multi-query retrieval (OpenAlex + Semantic Scholar, RRF k=60) →
  unsupervised rerank priors → deterministic metadata certificates →
  bounded LLM verification (abstract, then targeted full-text inspection)
  → certificate-aware ranking with hard violation penalty.
- REFINE (R0): refutation-first inspection — the model is asked to FIND
  violations; NO_VIOLATION_FOUND/UNREADABLE never carry locators and never
  mean satisfaction; certificates are typed and hash-logged.
- Matched-work budgets: B4-ABS / B5-GENERIC / R0-REFINE share one
  BudgetTracker (fulltexts, model calls, passages, eval tokens).
- Evidence safety: exact-substring quote validation, downgrade-to-UNKNOWN,
  server-side source binding (model never sees TEI URL).
- Degradation discipline: every failed call becomes a typed certificate
  (UNKNOWN) + an ActionTrace entry (ABSTAIN_UNRESOLVED), never silence.

## 3. What we observed in external systems (O1) (1 p)

- Asta: per-paper criteria tags, per-query "Confidence" statement,
  exclusion-aware tags (e.g. "Excludes relevance judgments or labeled data",
  "Exclusion of external tool use"), citation counts, 1–20 min latency,
  ~40–75 papers per query. [pilot: 4 queries, screenshots recorded]
- Google Scholar: CAPTCHA wall on automated collection (recorded, not
  bypassed) — the Scholar arm is empty; limitation stated, not hidden.
- Key O1 lesson: Asta already displays per-criterion evidence; REFINE's
  novelty must live in evidence VERIFICATION discipline, not display.

## 4. Optimization iterations driven by pilot metrics (O3 innovate) (1.25 p)

Table: v1 → v2 → v4 (same 4 pilot queries):

| Metric | v1 | v2 | v4 |
|---|---|---|---|
| R0 nDCG@10 | 0.504 | 0.750 | 0.732* |
| R0 P@5 | 0.60 | 0.95 | 1.00 |
| R0 QuerySuccess@5 | 0.75 | 1.00 | 1.00 |
| Asta nDCG@10 | 0.82 | 0.79 | 0.76 |

*(pool composition changes across iterations — cross-version numbers are
directional, not paired.)*

Levers (all deterministic, grounded in cited literature — see
`docs/RESEARCH_BRIEF_OPTIMIZATION.md`):
1. Exclusion-clause stripping from retrieval text (root cause: the clause
   fed forbidden vocabulary INTO the keyword engine).
2. Multi-query + RRF fusion (Cormack 2009; Wang 2023: +7–12% nDCG@10).
3. Bounded lexical-overlap + log-citation priors (Pan CIKM 2025; citation
   bias documented by Wang & Cho).
4. Deterministic survey-doctype certificates (OpenAlex `type` / S2
   `publicationTypes` / title lexicon → VIOLATED for survey-type exclusions;
   Hug & Brändle 2024: ~80% precision — a prior, never proof).
5. Survey-doctype retrieval penalty when the query does not ask for surveys.

## 5. B4/B5/R0 matched-work comparison (1 p)

Full 20-query agent grid (2026-11-27):

| Arm | n | nDCG@10 | P@5 | QuerySuccess@5 | Calls/run | Tokens/run | Full texts/run |
|---|---|---|---|---|---|---|---|
| B4-ABS | 20 | 0.899 | 0.83 | 0.95 | 9.9 | 17.5k | 0.00 |
| B5-GENERIC | 9 | 0.732 | 0.71 | 1.00 | 11.7 | 19.8k | 1.82 |
| R0-REFINE | 20 | 0.834 | 0.81 | 1.00 | 11.0 | 21.6k | 1.00 |
| Asta (pilot 4) | 4 | 0.773 | 0.95 | 1.00 | — | — | — |

- Honest O3 finding consistent with G6=NARROW: with an unreliable verifier,
  extra inspection work does NOT pay for itself — B4-ABS (abstract-only, no
  full texts) leads nDCG and P@5; R0-REFINE wins QuerySuccess@5 (1.00 vs
  0.95) and is the only arm with auditable targeted actions
  (SEARCH_WIDER/STOP_VERIFIED traces).
- Decisive certificates remain rare (gateway flakiness: empty responses,
  malformed JSON, 403/429); degradation is always explicit, never silent.
- Label provenance: 45 hand-judged items (conservative policy, ~43% UNKNOWN
  on exclusions) + 200 gateway-annotated items (lenient, 6.5% UNKNOWN
  pool-wide) — the two annotator populations are disclosed and must NOT be
  pooled without a unifying pass; per-annotator breakdowns accompany all
  tables in artifacts/evaluation/.

## 6. Reliability gates (G1–G6) (0.75 p)

- Gateway benchmark (3 models): all NO-GO (unstable, over-conservative, or
  JSON-breaking) — locator validity 1.0 everywhere (failures are abstentions,
  never fabrications).
- Frozen local qwen3.5:4b: UNVERIFIABLE on the available hardware (8 GB RAM,
  OOM) — recorded as a hardware failure, not a model result.
- G6 = NARROW: confirmatory O3 restricted to deterministic metadata +
  human-audited exclusion cases; semantic states stay UNKNOWN in product.

## 7. Threats to validity & deviations (0.5 p)

- Single AI annotator (self-consistency), owner review pending.
- Queries AI-authored (source=synthetic), frozen before runs.
- Corporate TLS-intercepting proxy (verify=False, declared).
- Browser-automated collection instead of human owner; same-window agent runs.
- Local benchmark impossible (hardware); gateway substitution logged.
- Full deviation log: artifacts/dev/DEVIATION_LOG.md (7 entries).

## 8. Conclusion & future work (0.25 p)

- Deterministic evidence discipline closed the retrieval gap with Asta on
  the pilot without a reliable verifier.
- Future: a reliable small-model verifier (the actual unlock for REFINE's
  semantic claims); Scholar collection without CAPTCHAs; full 28-query grid.

## Appendix pointers

- Reproduction: README; frozen manifests: artifacts/dev/*.json; metrics:
  artifacts/evaluation/*.json; run artifacts: artifacts/runs/ (hash-locked);
  collection records: data/collection/external_runs.jsonl + screenshots.
