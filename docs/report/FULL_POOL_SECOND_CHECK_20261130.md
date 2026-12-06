# Second check of the 440-pair primary evaluation pool

Date: 2026-11-30. This note records an additional quality check after the
project owner reported that an expert reviewed the current labels and left
them unchanged. The statement is bound to the original label file hash in
`artifacts/v5/full_20261130/primary/expert_attestation.json`. No separate
expert label export or item-level decisions were supplied, so inter-annotator
agreement cannot be computed. The labels originated from AI passes.

## Evidence and corrections

- The original 440-pair pool had 322 abstracts. A Semantic Scholar batch lookup
  supplied 58 more abstracts, each with an exact normalized title match and a
  recorded Corpus ID, bringing supplementary evidence coverage to 380/440.
  The original expert-attested labels were not overwritten.
- Of the 58 newly evidenced pairs, a second local-model pass differed on 47
  pairs (27 topical grades and 33 constraint states). This is a **triage
  signal**, not an independent human judgment: 35 second-pass assertions
  lacked an exact quote and were downgraded by the evidence audit. Nine grade
  disagreements affect a top-five position. All differences are in
  `s2check_disagreements.json` and the combined `priority_review_queue.jsonl`.
- On the three navigational queries, the original draft graded 22 related but
  non-target papers or target papers inconsistently. The post-check copy caps
  a non-target paper's direct-match grade at 2 and marks an exact target-title
  match as grade 3 with title evidence. It changes 22 pairs / 34 fields;
  each change is logged in `navigation_corrections.json`. The original label
  file remains intact. These corrections have not been re-attested by the
  expert.
- The review queue contains 63 unique pairs; 39 have a top-five placement or
  a navigational correction. It is a focused handoff for a further expert
  check, not a new gold set.

## Source coverage

| Arm | Top-ten slots lacking abstract, original | After S2 check | Top-five slots lacking abstract after S2 check |
|---|---:|---:|---:|
| Agent baseline | 1/80 | 1/80 | 0/40 |
| Agent generic full-text | 2/80 | 2/80 | 0/40 |
| Agent REFINE | 2/80 | 2/80 | 0/40 |
| Asta | 61/200 | 3/200 | 1/100 |
| Scholar natural query | 58/198 unique slots | 55/198 | 25/100 |

The Scholar comparison is particularly sensitive to title-only labels. With
the 118 original title-only pairs treated as unjudged, only 7 Asta and 4
Scholar queries retain complete top-ten point estimates. This is a
missingness sensitivity check, not a comparable subset estimate.

## Exploratory metrics from the post-check copy

The post-check copy is `ai_labels_postcheck.jsonl`; metric JSON files are in
`postcheck_evaluation/`. These are exploratory because the navigational
corrections await expert re-check and the original collection deviated from
randomized order, sentinel repeats and its matching window.

| Arm | Queries | nDCG@10 | P@5 |
|---|---:|---:|---:|
| Asta | 20 | 0.8760 | 0.960 |
| Scholar S-A | 20 | 0.7314 | 0.830 |
| Agent baseline | 8 | 0.7693 | 0.875 |
| Agent generic full-text | 8 | 0.8019 | 0.875 |
| Agent REFINE | 8 | 0.7268 | 0.850 |

Agent arms ran only the eight O3 queries. Their means must not be compared to
the 20-query external means without matching the query set. On the matched
eight queries, REFINE minus generic full-text nDCG@10 is -0.0751, with
Holm-adjusted p=0.2496. The direction does not support a retrieval-quality
gain, and the adjusted result does not establish a difference.

Only **one** pooled paper is labeled as violating an exclusion (a survey
identified in its title). ViolationRecall has a denominator on one of eight
O3 queries, and FalseAccept@5 is identical for the three agent arms. The
pre-registered exclusion hypothesis is therefore not resolved. The added
`ExclusionUnknown@5` reports unresolved exclusions separately from
`UsefulVerified@5`; its mean is 1.0 on each agent arm across eight queries.
`UsefulVerified@5` means topical positives supported with no *confirmed*
violation, not proof that exclusions are satisfied.

## Decision for the report

Report the full collection and these metrics as exploratory observations.
Do not claim a REFINE improvement on exclusion handling or human
inter-annotator agreement. Re-check the 63-item priority queue against the
new abstracts, retain the corrected navigational labels only after that
review, and rerun the same frozen analysis on the resulting label export.
