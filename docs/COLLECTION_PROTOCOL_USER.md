# External Collection Protocol — operating sheet for the owner (T24)

> Freeze date: 2026-11-25. Queries frozen in `data/queries/test_queries_primary.jsonl`
> (hash `90535cc1…`). Any query edit after this date = new version + deviation entry.
> Use the frozen query text and record browser provenance for each new run.

> **EXECUTION STATUS (2026-11-26):** the owner delegated execution to the AI
> researcher (see DEVIATION_LOG.md DEV-2026-11-25-04). Pilot collection
> COMPLETED 2026-11-25/26 by browser automation: Asta arm done for
> test-simple-01 (75), test-neg-01 (59), test-neg-03 (75), test-comp-02 (44) —
> records + screenshots in `data/collection/`. Scholar arm BLOCKED by CAPTCHA
> (recorded, not bypassed). Sentinel re-runs and the remaining 24 queries are
> queued for the next collection window. §5 known-item owner confirmation was
> NOT performed by a human — known items remain marked per their source
> (`stage1_audit_recorded` / `model_knowledge_high_confidence`).

> **FOLLOW-UP (2026-11-30):** the in-app browser collected all 20 frozen queries
> in Asta, Scholar S-A and Scholar S-B. The 60 validated records are in
> `data/collection/v5/external_runs.jsonl`; the separate Asta `test-simple-03`
> capture and the 42-run browser batch are retained as source files. Each run
> has ten ranked papers. This is agent-collected data with Vietnamese Scholar
> locale. Arm order was not randomized, sentinel repeats were not run, and the
> registered ±2-hour per-query window was not consistently met. These deviations
> are recorded in `artifacts/dev/DEVIATION_LOG.md`. The complete blinded pools
> are in `artifacts/v5/full_20261130/`; human-reviewed labels are still pending.

## 1. Arms (never merge in one table)

| Arm | System | Query text |
|---|---|---|
| A | Asta Find Papers (asta.allen.ai → Find Papers) | the query text verbatim from the JSONL |
| S-A | Google Scholar | the same text verbatim |
| S-B | Google Scholar | the keyword reformulation from `data/queries/test_scholar_armB.jsonl` |

- Run arms **one query at a time, all three within ±2 hours**, order randomized
  (flip a coin or use the pre-assigned order in the template).
- 5 sentinel queries: repeat `test-simple-01`, `test-nav-01`, `test-meta-01`,
  `test-neg-01`, `test-emerging-02` again at the END of the collection window
  to detect drift. Arm-B reformulations for sentinels are in the Arm-B file.
- Never replace a failed query ad hoc. Record the failure and move on.

## 2. Record per run (one JSON line per system-query run)

```json
{
  "query_id": "test-neg-01",
  "arm": "asta",
  "exact_query_text": "<what you actually typed>",
  "timestamp_utc": "2026-11-26T09:14:00Z",
  "locale": "en-US", "browser_profile": "personal-chrome",
  "sort_mode": "default",
  "top10": [
    {"rank": 1, "title": "...", "year": 2024, "venue": "...",
     "url_or_id": "https://doi.org/... or S2/OA id"}
  ],
  "latency_seconds": 245,
  "errors": "",
  "captcha_or_timeout": false,
  "fewer_than_10_results": false,
  "screenshot_file": "screenshots/asta_test-neg-01.png"
}
```

Save as `data/collection/external_runs.jsonl` (create the folder). Screenshots
into `data/collection/screenshots/`. Naming: `<arm>_<query_id>.png`.

## 3. Asta-specific notes

- Asta takes minutes per query; batch 3–4 queries per sitting and log start/end.
- Capture the final conclusion text and whether per-criterion evidence was
  shown (yes/no + one screenshot). This feeds O1 findings.
- If Asta returns "no papers found", record it as a valid outcome with the
  caveat text — not as an error.

## 4. Google Scholar notes

- Do **not** log in, do not change settings mid-window; fixed locale and
  incognito profile reduce drift.
- For S-B, use the frozen keyword reformulations file — never re-derive them.
- Copy the top-10 titles + links manually or via the browser; do not screenshot
  instead of recording titles.

## 5. Known-item reference check (before seeing ANY system output)

For `test-nav-01/02/03`, `test-neg-01`, `test-comp-02`, `test-neg-03`,
`test-emerging-01`: confirm the reference papers in
`data/queries/test_known_items.json` still look right to you and mark each
`owner_confirmed: true/false`. Do this BEFORE running those queries in Asta.

## 6. When done with a batch

Drop the filled JSONL + screenshots into the project and tell me. I will:
canonize + dedup + blind the pool, build the annotation export, and prepare
the first metric tables. Nothing needs to be formatted by hand.
