# Stage 2 Implementation Status

> Updated: 2026-12-02

## 2026-12-02 - extended evaluation pool

- Final primary pool: `artifacts/v5/full_20261203/` (517 pairs; B4, B5, R0, Asta and Scholar S-A on all 20 queries). Planted-violator experiment: `artifacts/v5/planted/`. See DEV-2026-12-02-02 and -03.

- The primary pool now has agent results for all 20 queries (519 pairs); B4/B5/R0
  are matched on the eight O3 queries only. 440 labels were carried over and 79
  were added with the local model; all remain AI drafts. See DEV-2026-12-02-01
  and `artifacts/v5/full_20261202/`.

## 2026-11-30 — current evaluation gate

- R0 completed all 20 frozen primary queries; 19 returned ten papers and one
  returned eight. OpenAlex was available for all; Semantic Scholar degraded on four.
- Browser collection now covers all 20 frozen queries in each of Asta, Scholar
  S-A and Scholar S-B: 60 external runs with ten ranked papers each, stored in
  `data/collection/v5/external_runs.jsonl`. Exact submitted texts, ranks,
  links and unique query-arm keys were validated.
- The rebuilt blinded primary pool has 440 query-paper pairs; the separate
  Scholar S-B sensitivity pool has 564. See `artifacts/v5/full_20261130/`.
  The primary pool now has an AI-labeled, evidence-audited draft for all 440
  pairs; 322 have abstracts. Of the labels, 78 carry prior owner-review
  provenance and 362 need item-level owner adjudication. All 44 initially
  unresolved model calls were recovered on retry. The review sheet is
  `artifacts/v5/full_20261130/primary/labeling_review_440.html`.
- The earlier 287-pair primary pool (272 abstracts enriched) and 319-pair
  sensitivity pool remain snapshots of the incomplete pilot collection.
- AI review draft covers all 287 pairs: 136 earlier owner-reviewed AI labels
  reused, 131 new suggestions, 20 unresolved calls. Sixty-four unsupported
  asserted quotes were downgraded to `UNKNOWN`. The HTML review sheet requires
  explicit confirmation of each item before exporting human-reviewed labels.
- The full AI draft has one provisional exclusion violation after evidence
  audit and six targeted semantic corrections. It is insufficient for the final
  O3 claim; confirmatory metrics and report conclusions await owner adjudication.
- A second check found 58 exact-title Semantic Scholar abstracts (supplementary
  coverage 380/440), 22 navigational-label corrections and 47 second-model
  disagreements. The owner reports that an expert retained the earlier labels
  unchanged; no separate item-level expert file exists. The original file is
  preserved, and a corrected copy plus 63-item review queue are in
  `artifacts/v5/full_20261130/primary/`. Exploratory metrics and limitations
  are documented in `docs/report/FULL_POOL_SECOND_CHECK_20261130.md`.
- An evidence-bounded assistant expert-review pass has now changed 41 records
  (57 fields), with an exact title/abstract quote logged for every asserted
  replacement. Its audited review copy and 440-item owner handoff sheet are in
  `artifacts/v5/full_20261130/primary/`; see
  `docs/report/EXPERT_LABEL_REVIEW_20261201.md`. This remains an AI-assisted
  review, not a human gold set: 321 records still require item-level owner
  confirmation and 60 records are title-only.

## 2026-11-29 — corrections after the pilot

Details and evidence: `artifacts/dev/DEVIATION_LOG.md`, entries DEV-2026-11-29-01 to 06.
Sections below this one describe the earlier state.

- LangGraph drives the live path; a local-model query planner replaces regex-only parsing.
- B4/B5/R0 share one snapshot per query and matched inspection caps.
- Fixed: pooling bug, ViolationRecall definition, survey-violation overwrite and the
  other verification and dedup defects.
- Local `qwen3.5:4b` benchmark ran on this machine: **NO-GO** both with the literal frozen
  request (empty answers) and with thinking off (state accuracy 0.312).
- Open: human Asta and Scholar collection, human labels, report, video.

| Task criterion | State |
|---|---|
| O1 observation and comparison | Asta on 4 pilot queries; Scholar has no test-set results |
| O2 working service | Runs end to end locally; final evaluation pending |
| O3 evidence | Matched design in place; no conclusion until human labels exist |
| Deliverables | Report is a stale skeleton; no video |

## Delivered now (adds M3/M4 — tasks T12–T21)

- Three explicit run variants behind one shared orchestration (`variants.py`):
  `baseline_abs` (B4-ABS), `generic_fulltext` (B5-GENERIC), and `refine`
  (R0-REFINE), each recorded in every run artifact with `budget_profile`.
- Section-aware, deterministic, budget-capped passage retrieval over TEI
  (`passages.py`): lexical overlap scoring with a small priority-section bonus
  that can never outweigh overlap; greedy character packing.
- REFINE disqualifier construction (`refine.py`): at most two domain-preserving
  queries per exclusion, derived only from the exclusion predicate; negation
  words are stripped and no expansion may add a new predicate.
- Refutation-first inspection: for top candidates with unresolved exclusions,
  fetch OA TEI, retrieve disqualifier-targeted passages, ask the local verifier
  for `VIOLATED` / `EXPLICITLY_EXCLUDED` / `NO_VIOLATION_FOUND` / `UNKNOWN`,
  and validate each quote as an exact substring of the claimed passage.
  `NO_VIOLATION_FOUND` and `UNREADABLE` never carry a locator and never count
  as satisfaction.
- Matched-work budgets (T17): B5 and R0 share one BudgetTracker with identical
  caps for full texts opened, passages judged, model calls, and eval tokens;
  the abstract stage also draws from the same budget. Search-wider fires only
  in the refine variant when confirmed violations dominate, as one bounded
  round judged on new unique papers.
- Certificate-aware ranking: confirmed violations are hard-penalized below all
  non-violated papers; only `SUPPORTED` states earn a bonus; `UNKNOWN` and
  `NO_VIOLATION_FOUND` never earn it.
- Full-text locators are bound server-side: the model never sees the TEI URL;
  the fetch URL is attached before validation so an asserted state must quote
  an exact substring of the supplied passage at the claimed `tei_path`.
- Action trace (`STOP_VERIFIED` / `READ_DEEPER` / `SEARCH_WIDER` /
  `ABSTAIN_UNRESOLVED`) with per-action actual work and budget snapshot in
  every artifact; unknown variant names are refused at the API boundary.
- Integration test matrix (offline, mocked providers/LLM/TEI): baseline never
  opens full text; violation located with locator and ranked last; full text
  unavailable → `UNREADABLE`; budget exhaustion → explicit abstention;
  provider failure → visible degraded warning; deterministic replay ranks;
  matched full-text budget between generic and refine; invalid quote →
  `UNKNOWN`; unknown variant rejected.
- Verified live degradation: with outbound network unavailable, both providers
  report `failed`, warnings list the degradation, zero papers are returned,
  and the run artifact preserves the provider error — no fabricated results.

## Delivered previously (M1/M2 baseline)

- FastAPI service: `GET /health`, `POST /v1/search`, `GET /v1/replay/{run_id}`.
- Thin LangGraph flow: `plan → retrieve → certify`.
- Concurrent Semantic Scholar and OpenAlex provider adapters.
- Conservative DOI/title deduplication and reciprocal-rank fusion.
- Typed query plan: original query, year predicate, and exclusion predicate.
- Typed evidence certificates: deterministic year checks; semantic/exclusion claims default to `unknown` until evidence verification exists.
- OpenAlex OA-content availability plus bounded TEI XML retrieval and deterministic XPath passage locators.
- Immutable JSON run artifacts: canonical response, raw provider payloads, UTC timestamp, and SHA-256.
- Strict development annotation schemas with polarity/state validation, evidence requirements, query fingerprints, and duplicate-judgment checks.
- M1 development data freeze: 12 synthetic queries, 12 OpenAlex candidate pools with raw payloads, 48 blinded unlabeled paper×constraint pairs, rubric, query manifest, and pending reliability manifest.
- M2 L1–L3: bounded/cached Ollama JSON client, exact abstract/TEI quote validator, polarity-safe B4-ABS prompt and typed response schemas.
- Unit tests covering parser preservation, fusion/provenance, replay binding, graph topology, TEI parsing, local-model inventory, and annotation integrity.

## Verified evidence

- `uv sync --extra dev`: completed with CPython 3.12 (recreated after the base
  interpreter moved; system-certs flag used for TLS).
- `ruff check src tests`: clean.
- `pytest -q`: 47 passed (25 previous + 22 new for T12–T21).
- Live graph smoke test created `artifacts/runs/run_20261124T033602Z_a4a5cd3e.json`.
- TEI smoke test on OpenAlex work `W3168349256`: 135 passages extracted from 164,595 bytes of OA XML.
- Ollama 0.40.16 installed and `qwen3.5:4b` pulled successfully (digest `d8b0f5e9760…`, 4.2B Q4_K_M, 3.32 GB on disk). A JSON-only smoke test returned valid structured output in about 0.7 seconds after warm-up.
- Live end-to-end smoke on 2026-11-25 exercised both variants; outbound network was blocked in the execution sandbox, so providers reported `failed` and the run recorded the degraded state as designed (see Delivered now).
- OpenAlex returned 20 candidates. Semantic Scholar returned HTTP 429 without a key; this is recorded as `degraded`, not hidden.

## Active constraints

- Windows Application Control blocks uv's temporary editable-build launcher and virtual-environment console-script launchers. The service is verified with `.venv\\Scripts\\python.exe -m ...` and source-tree `PYTHONPATH=src`; `tool.uv.package=false` is a documented workaround.
- Windows Application Control still blocks some virtual-environment console-script launchers; run tests through `.venv\\Scripts\\python.exe -m pytest`.
- OpenAlex and Semantic Scholar keys are configured locally in the ignored `.env`; a live probe now returns 20 candidates from each provider. The frozen M1 dataset remains intentionally OpenAlex-only for reproducibility.
- M1 reliability manifest is intentionally `awaiting_human_labels`; no semantic quality claim is made before D7 double-labeling and adjudication.
- Ollama smoke test succeeded with `qwen3.5:4b`; digest is recorded in `.env` and the reliability manifest, while prompt SHA-256 is recorded in the manifest.

## Next P0 gates

1. **T22 DONE (2026-11-25)**: 20 primary + 8 O3 queries frozen by the AI researcher at the owner's direction (declared downgrade DEV-2026-11-25-02; owner review still required). Files hash-locked in `artifacts/dev/test_queries_manifest.json`; Arm-B Scholar reformulations frozen; known-item sets limited to Stage-1 audited papers or explicitly marked `model_knowledge_high_confidence`.
2. **T23 DONE**: pre-registered run configuration frozen in `artifacts/dev/run_config_manifest.json` (all file hashes, budgets, verifier config, gate thresholds, collection protocol).
3. **T24 READY**: `docs/COLLECTION_PROTOCOL_USER.md` — the owner runs Asta/Scholar in a normal browser and drops `data/collection/external_runs.jsonl` + screenshots back.
4. **T26 SKELETON DONE**: `scripts/analyze_evaluation.py` validates input completeness and refuses to emit any metric cell until frozen runs + labels exist.
5. Pending: local Ollama benchmark for the frozen G6 decision; live end-to-end service verification once network allows.

## D7 label status (updated 2026-11-25)

- `data/annotations/dev_pairs_ai_annotator_A.jsonl`: 48/48 pairs labeled; validation report at `artifacts/dev/label_validation_report.json` — 0 missing, 0 duplicates, 0 polarity/schema violations, 13/13 asserted-state quotes valid, 0 full-text-depth violations.
- `artifacts/dev/reliability_manifest.json` frozen hashes re-verified intact (query file, unlabeled pair file, pair key map, rubric, prompt template all match); `pair_file_sha256` refers to `dev_pairs_unlabeled.jsonl`, the blinded source file, and the AI input was confirmed 1:1 against it.
- Manifest status advanced to `complete` with `annotator_count=1`: labels are AI-generated and personally reviewed by the project owner. Per the frozen plan this is self-consistency, not inter-annotator agreement, and O3 claims must be narrowed accordingly.


## 2026-12-03

- Report: strengths/weaknesses, placement table, per-type results, inspector on real
  violators (`artifacts/v5/real_violators/`), post-hoc attribution check
  (`artifacts/v5/attribution_gate/`). Open: author items in report sections 2.2, 6, 7; video; commit.
