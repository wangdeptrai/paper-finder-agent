# Stage 2 — M2 Local LLM and Evidence-Safe Certificates

> Version: 1.0  
> Date: 2026-11-24  
> Scope: T07–T09 from `STAGE2_NEXT_TASKS.md`

## Subtask sequence

| ID | Subtask | Status | Output |
|---|---|---|---|
| L1 | Implement bounded Ollama JSON client | complete | `src/paperfinder/llm_client.py` |
| L2 | Add exact quote/locator validator | complete | `src/paperfinder/evidence.py` |
| L3 | Add versioned B4-ABS prompt and typed response | complete | `prompts/b4_abs_v1.txt`, `src/paperfinder/verification.py` |
| L4 | Add mocked transport and polarity tests | complete | `tests/test_llm_client.py`, `tests/test_evidence.py` |
| L5 | Run lint/test and record model/prompt hashes | complete | implementation status + artifacts |
| L6 | Benchmark Qwen and select comparator | gated | requires D7 human labels; no fabricated metrics |

## Contracts

- Ollama requests use `/api/generate`, `stream=false`, JSON format, bounded context/output, and temperature `0`.
- Only transport/server failures may be retried. Malformed JSON is a visible degraded result and is never silently retried or repaired.
- Cache keys include model, prompt, and generation bounds. No fallback to another model is allowed.
- Evidence quotes retain both the original model string and a whitespace-normalized string. Asserted semantic states are downgraded to `UNKNOWN` unless the normalized quote is found in the supplied abstract/TEI passage and its locator is valid.
- The prompt preserves the original query, topical intent, paper metadata, and every constraint. Topical grade is separate from per-constraint polarity.
- D7 remains a human gate; T10/T11 benchmark claims cannot be produced from synthetic labels.

## Verification commands

```powershell
cd D:\demo_v2\paper-finder
$env:PYTHONPATH="src"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests scripts
```
