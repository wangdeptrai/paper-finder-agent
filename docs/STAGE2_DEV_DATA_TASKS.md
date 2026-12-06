# Stage 2 — M1 Development Data Tasks

> Version: 1.0
> Date: 2026-11-24
> Scope: T03–T06 from `STAGE2_NEXT_TASKS.md`
> Data policy: synthetic development queries are allowed for engineering gates, but they cannot be reported as researcher-originated needs.

## Subtask sequence

| ID | Subtask | Status | Output |
|---|---|---|---|
| D1 | Create 12 synthetic dev queries across six categories | complete | `data/queries/dev_queries.jsonl` |
| D2 | Validate and freeze query file | complete | `artifacts/dev/dev_query_manifest.json` |
| D3 | Collect OpenAlex-only candidate pools | complete | `artifacts/dev_candidates/*.json` |
| D4 | Stratify 40–60 paper×constraint pairs | complete | `data/annotations/dev_pairs_unlabeled.jsonl` + blinded key map |
| D5 | Write annotation rubric and hash inputs | complete | `data/annotations/rubric.md` |
| D6 | Create reliability manifest | complete, awaiting humans | `artifacts/dev/reliability_manifest.json` |
| D7 | Independent human labels and adjudication | human-required | not fabricated by the agent |

## D1 — Query design

The current set has 12 queries: 2 simple semantic, 2 navigational, 2 metadata, 2 compositional, 3 negative, and 1 emerging. All records use `source=synthetic`. They are engineering/dev queries, not final test queries.

## D2 — Freeze contract

The query manifest records the SHA-256 of the canonical JSONL file, category counts, provider mode, and whether query text was changed after candidate collection. Any query edit requires a new manifest version.

## D3 — Candidate collection

Collection uses the configured OpenAlex-only provider mode, top-20 results per query, raw response retention, DOI/title provenance, and full-text availability metadata. Semantic Scholar is not silently substituted while its key is pending.

## D4 — Pair sampling

The sampler targets four papers per query and balances constraints within each query. It caps the result at 60 pairs and refuses to produce fewer than 40 pairs unless the provider returns too few candidates; such a shortfall is recorded.

The resulting records deliberately contain no labels. They use blinded `paper-*` keys; the recoverable key map is kept separately in `artifacts/dev/pair_key_map.json` and is not part of the annotator input.

## D5 — Human-label contract

The rubric separates topical relevance (0–3) from constraint state. For exclusions, `VIOLATED`, `EXPLICITLY_EXCLUDED`, `NO_VIOLATION_FOUND`, `UNKNOWN`, and `UNREADABLE` are distinct. `NO_VIOLATION_FOUND` is unresolved, never satisfaction. An asserted state must cite a valid quote/locator unless the constraint is deterministic metadata.

## D6 — Reliability gate

The manifest is intentionally `awaiting_human_labels`. It records all input hashes (including the blinded-key map) and model digests but does not claim reliability. D7 must add two independent annotator labels, adjudication, agreement, and missingness before Qwen semantic reliability is treated as a gate.

## Verification commands

```powershell
cd D:\demo_v2\paper-finder
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe scripts\collect_dev_candidates.py
.\.venv\Scripts\python.exe -m pytest -q
uv run ruff check src tests scripts
```

## Current gate

Engineering can proceed to the Ollama benchmark client with the unlabeled pair file, but no semantic model is selected and no human reliability claim is made until D7 is complete.

