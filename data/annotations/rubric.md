# Development Annotation Rubric v1

## Topical relevance

- `0` irrelevant to the topical intent.
- `1` marginal/contextual relationship only.
- `2` substantially relevant but not a direct match.
- `3` directly addresses the topical intent.

Topical relevance is judged independently of hard-constraint satisfaction.

## Positive constraints

- `SUPPORTED`: direct metadata or text evidence supports the predicate.
- `CONTRADICTED`: metadata or text evidence contradicts the predicate.
- `UNKNOWN`: evidence is absent, conflicting, or insufficient.
- `UNREADABLE`: required source could not be inspected.

## Exclusion constraints

- `VIOLATED`: a located passage shows that the forbidden property/method is used or present.
- `EXPLICITLY_EXCLUDED`: a located author statement explicitly says the forbidden property/method is not used or present.
- `NO_VIOLATION_FOUND`: inspected evidence did not reveal a violation; this remains unresolved and is not satisfaction.
- `UNKNOWN`: evidence is conflicting or insufficient.
- `UNREADABLE`: required source could not be inspected.

## Evidence rule

Every asserted semantic state must include an exact quote and source locator. Absence of a keyword is never proof of an exclusion. Metadata-only constraints may use deterministic metadata evidence.

