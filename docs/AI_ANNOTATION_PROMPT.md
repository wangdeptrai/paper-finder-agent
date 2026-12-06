# AI Annotator Prompt — Development Reliability Pilot

## Files to attach

Attach exactly these two files:

1. `data/annotations/dev_pairs_ai_input.jsonl`
2. `data/annotations/rubric.md`

Do **not** attach `artifacts/dev/pair_key_map.json`, candidate raw pools, model outputs from another annotator, or the reliability manifest. Those files can leak provider identity or create confirmation bias.

This packet is an AI-labeling pilot. Its outputs must not be described as human inter-annotator agreement unless a human independently reviews and adjudicates them.

## Prompt to copy

```text
You are an independent evidence annotator for a scholarly-paper search evaluation.

INPUT FILES
- dev_pairs_ai_input.jsonl: one JSON object per line; each line contains the query, topical intent, paper×constraint item, and safe metadata fields.
- rubric.md: the only labeling rubric. Follow it exactly.

TASK
Annotate every input line exactly once. Preserve query_id, paper_id, and constraint.id exactly.
Do not skip records, reorder fields unpredictably, merge records, or add records.
Return one JSON object per line and no markdown, preamble, or commentary.

BIAS AND EVIDENCE RULES
1. You are blind to model predictions and provider key mappings. Do not use another annotator's output.
2. Use only the title, abstract, and metadata supplied in the input. Do not browse the web and do not infer missing fields.
3. Never invent a quote, locator, publication year, venue, OA status, method, or citation.
4. Topical relevance (topical_grade 0–3) is independent of hard-constraint state.
5. Positive/metadata constraints allow only: supported, contradicted, unknown, unreadable.
6. Exclusion constraints allow only: violated, explicitly_excluded, no_violation_found, unknown, unreadable.
7. For an exclusion, absence of a keyword is never proof of satisfaction.
8. Use no_violation_found only when the supplied text was inspected and did not reveal a violation; this remains unresolved, not satisfied.
9. If abstract is null or the required source cannot be inspected from the attachment, use unreadable. If an abstract is present but insufficient or ambiguous, use unknown.
10. An asserted semantic state (supported, contradicted, violated, explicitly_excluded) requires an exact quote copied from the supplied abstract. If no exact quote exists, use unknown/unreadable instead.
11. For deterministic metadata constraints, use only `metadata.year`, `metadata.venue`, and `metadata.is_open_access`. No quote is required for a deterministic metadata state; explain the field used in notes. If the required field is null, use unknown or unreadable.

LOCATOR RULE
For a quote from the attached abstract, use:
"evidence": {
  "source_depth": "abstract",
  "source_url": null,
  "quote": "EXACT substring copied from abstract"
}
For unknown, unreadable, or no_violation_found, evidence may be null. Never put a paraphrase in quote.

OUTPUT SCHEMA (one object per input line)
{
  "query_id": "copy exactly",
  "paper_id": "copy exactly",
  "constraint_id": "copy constraint.id exactly",
  "constraint_kind": "metadata|positive|exclusion",
  "deterministic": false,
  "topical_grade": 0,
  "state": "supported|contradicted|violated|explicitly_excluded|no_violation_found|unknown|unreadable",
  "evidence": null,
  "annotator_id": "SET_THIS_TO_A_UNIQUE_MODEL_ID",
  "adjudication_status": "independent",
  "notes": "Short evidence-based explanation; mention missing abstract/metadata when relevant."
}

QUALITY CHECK BEFORE RETURNING
- Count output lines and input lines; they must match.
- Verify every ID is copied exactly.
- Verify state is compatible with constraint_kind.
- Verify every asserted semantic state has an exact quote from the supplied abstract.
- Verify no_violation_found is never described as satisfaction.
- Verify JSON is valid on every line.
```

## Running independent annotators

Send the same two files and the same prompt to at least two separate models. Change only `annotator_id`, for example:

- `ai_annotator_gpt_v1`
- `ai_annotator_claude_v1`
- `ai_annotator_gemini_v1`

Save each response as its own JSONL file. Do not let the second model see the first output. Keep model name, version, date, and prompt hash alongside each response.

## Important limitation

These outputs can support an AI-labeling pilot, weak supervision, or disagreement triage. They do not satisfy the plan's human D7 gate by themselves. A human must independently review/adjudicate before reporting human reliability or using the labels as confirmatory benchmark ground truth.
