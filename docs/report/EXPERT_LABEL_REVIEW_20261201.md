# Assistant expert review of the 440-pair label pool

Date: 2026-12-01.

This is a bounded, evidence-backed **assistant review**, not a substitute for a
human gold-standard annotation. It preserves the owner-attested label export
and produces a separate review copy for final owner verification.

## Scope and decision rule

The review examined high-impact disagreements, direct-match anomalies, and
explicit exclusion evidence in the 440-pair primary pool. A label was changed
only when the replacement was supported by an exact substring of the supplied
title or abstract. Absence of evidence was never converted into a clearance.

- Evidence available: abstracts for 380/440 pairs; 60 remain title-only.
- Input: `ai_labels_postcheck.jsonl` (SHA-256
  `c137fc74c54b049db2b3689588ddc5d052d0b5f938c07a448314a11c976ef661`).
- Output: `expert_reviewed_labels_audited.jsonl` (SHA-256
  `59b9dd141a4abe1f8f4fddecdcef94185db6383b23e011e2d305e371a68fa4cc`).
- The original AI and owner-attested exports were not overwritten.

## Review result

- 43 candidate records were inspected; 41 records changed across 57 fields.
- Main corrections: explicit surveys/reviews; fine-tuning and labeled-training
  exclusions; direct topical evidence; and overly broad topical grades.
- Each edit, its prior value, exact quote, and rationale is recorded in
  `artifacts/v5/full_20261130/primary/expert_priority_corrections.json`.
- A second mechanical audit made **no additional correction**. The resulting
  set has 41 `expert_reviewed_assistant`, 78 `owner_reviewed_prior_label`, and
  321 `needs_owner_review` records. Its audit report is
  `artifacts/v5/full_20261130/primary/expert_review_audit_report.json`.

## Recomputed exploratory analysis

The revised labels raise the pooled count of direct exclusion violations from
one to eleven; only three of the eight O3 queries now have at least one
violation in the judged pool. On all eight O3 queries, REFINE remains below
generic full-text on nDCG@10 by 0.0751; the paired exact p=0.0312 becomes
Holm-adjusted p=0.2496. It does not establish a difference. Results are in
`artifacts/v5/full_20261130/primary/expert_review_evaluation/`.

The collection-order, matching-window, and title-only-evidence limitations
recorded in the second-check report still apply. No claim of human
inter-annotator agreement or confirmatory efficacy follows from this pass.

## Owner handoff

Open `artifacts/v5/full_20261130/primary/labeling_expert_review_440.html`.
It contains all 440 items prefilled from the audited assistant-review copy;
exporting it after explicit review creates a distinct owner label file.
