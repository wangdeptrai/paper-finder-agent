# Frozen Evaluation Protocol v1 (pre-registration draft)

> Status: draft to freeze before final data collection
> Date: 2026-11-24

## 1. Systems

- A: live Asta Find Papers.
- S-A: Google Scholar, identical natural-language query.
- S-B: Google Scholar, pre-registered keyword reformulation; separate sensitivity analysis.
- P: proposed agent, final treatment chosen on development data.

## 2. Query allocation

| Class | Primary test | O3 subset |
|---|---:|---:|
| Simple semantic | 4 | 0 |
| Navigational | 3 | 0 |
| Metadata | 3 | 0 |
| Compositional | 4 | up to 4 with exclusions |
| Negative/exclusion | 4 | 4 |
| Emerging/cross-disciplinary | 2 | 0 |
| **Total** | **20** | **8** |

Development has 10–12 non-overlapping queries. Freeze query text, intent, hard constraints, category, and target/reference papers before viewing final-system results.

## 3. Collection

For every system-query run record:

- query ID and exact submitted text;
- system/arm, timestamp with timezone, locale, browser profile, sort mode;
- top-10 rank, title, authors, year, venue, DOI/S2/OpenAlex ID, URL;
- system snippet/explanation only as provenance, not as canonical judging evidence;
- latency, errors, CAPTCHA, timeout, duplicate, and fewer-than-ten-result flags;
- screenshot or exported trace where allowed.

Run all systems for a query on the same day, ideally within ±2 hours, in randomized order. Use five sentinel queries to detect temporal drift. Never replace a failed query ad hoc.

## 4. Candidate pool and blinding

Primary pool = union top-10 from A, S-A, and P for all 20 queries. Deduplicate by DOI/S2/OpenAlex ID and then conservative normalized-title matching. O3 extension = union top-5 from B4-ABS, B5-GENERIC, and R0-REFINE for eight O3 queries.

Create one canonical record per query-paper containing title, abstract, authors, year, venue, IDs, and accessible full-text evidence locator. Hide source system and rank.

## 5. Labels

Topical relevance, ignoring hard constraints:

- 0: irrelevant;
- 1: marginal/context only;
- 2: substantially relevant;
- 3: directly satisfies the topical need.

Positive semantic constraint:

- supported;
- contradicted;
- unknown.

Exclusion constraint:

- violated;
- explicitly excluded by authors;
- no violation found in inspected evidence;
- unreadable/unavailable.

`no violation found` and `unreadable` map to final `UNKNOWN`; neither is satisfaction.

Evidence locator validity:

- valid and decisive;
- related but insufficient;
- unrelated/incorrect;
- inaccessible.

Two annotators independently label every O3 item and a stratified 25% of the primary pool. Adjudicate disagreements without seeing system identity.

## 6. Variants and matched work

- B4-ABS: metadata + abstract verification, no extra action.
- B5-GENERIC: generic full-text passage inspection.
- R0-REFINE: disqualifier-targeted full-text inspection.
- H0-HALT: evidence-coverage stop diagnostic.
- E0-ESENS: optional negative-reranking diagnostic.

B5 and R0 share the same frozen initial candidates and receive identical caps for full texts opened, passages judged, unique papers judged, model calls, tokens, and provider credits. Report any exposure mismatch caused by missing OA text.

## 7. Metrics

External:

- nDCG@10;
- Precision@5 (relevant = topical grade ≥2);
- QuerySuccess@5;
- MRR for navigational queries;
- expert known-item coverage;
- judged@k and missingness bounds.

O3 confirmatory:

- FalseAccept@5 (lower is better);
- ViolationRecall@5 (higher is better);
- LocatorPrecision;
- UsefulVerified@5;
- UNKNOWN/abstention rate;
- provider calls, full texts, candidates judged, tokens, credits, and latency.

Primary O3 comparisons: R0–B4 and R0–B5. Use paired query-level differences, win/tie/loss, paired bootstrap 95% intervals, and exact paired permutation/sign tests. Apply Holm correction across confirmatory metrics. Treat N=8 as exploratory.

## 8. Reliability gates

Before freeze, sample 40–60 development paper×constraint pairs across metadata, positive semantic, and exclusion constraints. Measure state confusion, violation precision/recall, UNKNOWN behavior, and evidence-locator validity for each local-model candidate.

- GO: evidence behavior supports the exploratory experiment.
- NARROW: restrict confirmatory claims to deterministic metadata plus human-audited exclusion cases.
- NO-GO: keep the system but omit automated verification claims.

JSON validity is not semantic reliability.

## 9. Deviations

Any post-freeze change to queries, prompts, model digest, provider mix, ranking, state rules, budgets, or analysis creates a new version and a dated deviation entry. Null results and failures remain in the final tables.

