"""Benchmark a local Qwen candidate against the frozen dev reliability set (T10).

Usage:
  python scripts/benchmark_local_model.py --think off --run-name NAME
  python scripts/benchmark_local_model.py                # configured model
  python scripts/benchmark_local_model.py --model qwen3:4b-instruct-2507-q4_K_M
  python scripts/benchmark_local_model.py --mock         # offline self-test

Prerequisites:
- Ollama serving at OLLAMA_BASE_URL with the configured model pulled.
- artifacts/dev/reliability_manifest.json with status=complete and hashes intact.

The run is fully cached by prompt hash: re-running never re-asks the model the
same question, and every raw response is retained in responses.jsonl.

Frozen gate thresholds (decided 2026-11-25, before any benchmark run, per the
V5 plan's reliability-gate section):
- GO:     json_validity >= 0.95 AND state_accuracy >= 0.70 AND
          asserted_locator_validity >= 0.95 AND unknown_rate <= 0.60
- NARROW: thresholds missed but the pipeline stays usable with degraded claims
- NO-GO:  semantic verification unusable; omit automated verification claims

With a single violated dev pair, violation precision/recall are reported but
do NOT gate the decision (the sample is too small); the report marks them
exploratory.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paperfinder.config import Settings
from paperfinder.verification import (
    AbstractVerificationRequest,
    AbstractVerificationResponse,
    VerificationConstraint,
    render_b4_abs_prompt,
    sanitize_b4_abs_response,
)

ART = ROOT / "artifacts" / "dev"
PAIRS_PATH = ROOT / "data" / "annotations" / "dev_pairs_ai_input.jsonl"
LABELS_PATH = ROOT / "data" / "annotations" / "dev_pairs_ai_annotator_A.jsonl"
MANIFEST_PATH = ART / "reliability_manifest.json"

ASSERTED_STATES = {"supported", "contradicted", "violated", "explicitly_excluded"}

GATE_THRESHOLDS = {
    "json_validity_min": 0.95,
    "state_accuracy_min": 0.70,
    "asserted_locator_validity_min": 0.95,
    "unknown_rate_max": 0.60,
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_request(record: dict) -> AbstractVerificationRequest:
    """One B4-ABS request from a blinded dev pair.

    The blinded input carries no source URL, so a stable synthetic locator URL
    is bound per pair; the model must echo it back for an asserted abstract
    state to survive sanitization.
    """

    constraint = record["constraint"]
    return AbstractVerificationRequest(
        original_query=record["query"],
        topical_intent=record["topical_intent"],
        paper_id=record["paper_id"],
        title=record["title"],
        abstract=record.get("abstract"),
        abstract_url=f"dev://{record['paper_id']}",
        constraints=[
            VerificationConstraint(
                id=constraint["id"],
                kind=constraint["kind"],
                text=constraint["text"],
                normalized_predicate=constraint["normalized_predicate"],
                deterministic=constraint["deterministic"],
            )
        ],
    )


def call_ollama(
    client: httpx.Client,
    base_url: str,
    model: str,
    prompt: str,
    settings: Settings,
    think: bool | None = None,
) -> tuple[dict | None, float, int | None, str | None]:
    """One bounded generate call; returns (envelope, latency_ms, eval_count, error)."""

    started = time.perf_counter()
    # ``think=None`` sends the literal frozen request (the runner's default).
    options = {} if think is None else {"think": think}
    try:
        response = client.post(
            f"{base_url}/api/generate",
            json={
                **options,
                "model": model,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": settings.ollama_temperature,
                    "num_ctx": settings.ollama_num_ctx,
                    "num_predict": settings.ollama_num_predict,
                },
            },
            timeout=httpx.Timeout(settings.llm_timeout_s),
        )
        response.raise_for_status()
        envelope = response.json()
        latency = (time.perf_counter() - started) * 1000
        text = envelope.get("response")
        if not isinstance(text, str):
            return None, latency, None, "missing_response_text"
        return {"raw_text": text}, latency, envelope.get("eval_count"), None
    except (httpx.HTTPError, ValueError) as exc:
        return None, (time.perf_counter() - started) * 1000, None, str(exc)


def call_openai(
    client: httpx.Client,
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    *,
    temperature: float,
    max_tokens: int,
) -> tuple[dict | None, float, int | None, str | None]:
    """One OpenAI-compatible chat completion with JSON output (gateway mode)."""

    started = time.perf_counter()
    try:
        response = client.post(
            f"{base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": model,
                "messages": [
                    {
                        "role": "system",
                        "content": "Return exactly one JSON object and no markdown.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=httpx.Timeout(90.0),
        )
        response.raise_for_status()
        payload = response.json()
        latency = (time.perf_counter() - started) * 1000
        message = (payload.get("choices") or [{}])[0].get("message") or {}
        text = message.get("content")
        if not isinstance(text, str) or not text.strip():
            return None, latency, None, "missing_response_text"
        usage = payload.get("usage") or {}
        eval_count = usage.get("completion_tokens")
        if not isinstance(eval_count, int):
            eval_count = None  # reasoning models may return nested usage details
        return {"raw_text": text}, latency, eval_count, None
    except (httpx.HTTPError, ValueError) as exc:
        return None, (time.perf_counter() - started) * 1000, None, str(exc)


def installed_digest(base_url: str, model: str) -> str | None:
    """Digest of the model the runner will actually load."""

    try:
        models = httpx.get(f"{base_url}/api/tags", timeout=10).json().get("models", [])
    except (httpx.HTTPError, ValueError):
        return None
    return next((item.get("digest") for item in models if item.get("name") == model), None)


def load_cache(path: Path) -> dict[str, dict]:
    if not path.is_file():
        return {}
    return {item["prompt_sha256"]: item for item in load_jsonl(path)}


def mock_handler(request: httpx.Request) -> httpx.Response:
    """Deterministic mock for --mock self-testing of the benchmark pipeline."""

    body = json.loads(request.read().decode("utf-8"))
    payload = json.loads(body["prompt"].split("INPUT:\n", 1)[1])
    abstract = (payload.get("abstract") or "").lower()
    decisions = []
    for constraint in payload["constraints"]:
        if constraint["kind"] == "exclusion":
            # Behave like an abstract-only verifier: never assert from absence.
            state = "unknown"
        elif constraint["deterministic"]:
            state = "supported"
        elif "survey" in abstract:
            state = "supported"
            decisions.append({
                "constraint_id": constraint["id"],
                "constraint_kind": constraint["kind"],
                "state": state,
                "rationale": "mock abstract quote",
                "evidence": {
                    "source_depth": "abstract",
                    "source_url": f"dev://{payload['paper_id']}",
                    "quote": (payload.get("abstract") or "no abstract available")[:40],
                },
            })
            continue
        else:
            state = "unknown"
        decisions.append({
            "constraint_id": constraint["id"],
            "constraint_kind": constraint["kind"],
            "state": state,
            "rationale": "mock",
        })
    output = json.dumps({
        "original_query": payload["original_query"],
        "paper_id": payload["paper_id"],
        "topical_grade": 2,
        "decisions": decisions,
    })
    return httpx.Response(200, json={"model": "mock", "response": output, "eval_count": 7})


def run(args: argparse.Namespace) -> int:
    # The benchmark pins its generation bounds so pipeline settings cannot
    # silently change the frozen configuration.
    settings = dataclasses.replace(
        Settings.from_env(),
        ollama_num_ctx=args.num_ctx,
        ollama_num_predict=args.num_predict,
        ollama_temperature=0.0,
    )
    model = args.model or settings.ollama_model
    digest = settings.ollama_model_digest or "unknown-digest"

    # Freeze-integrity gate: refuse to benchmark against a stale manifest.
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if manifest["status"] != "complete":
        print("ABORT: reliability manifest is not complete; labels are not frozen.")
        return 2
    # The manifest hashes the frozen blinded pair file; the AI input file is a
    # derived view and must map 1:1 onto it.
    unlabeled_path = ROOT / "data" / "annotations" / "dev_pairs_unlabeled.jsonl"
    if sha256_file(unlabeled_path) != manifest["pair_file_sha256"]:
        print("ABORT: frozen unlabeled pair file hash does not match the manifest.")
        return 2
    frozen_keys = {
        (r["query_id"], r["paper_id"], r["constraint"]["id"])
        for r in load_jsonl(unlabeled_path)
    }
    input_keys = {
        (r["query_id"], r["paper_id"], r["constraint"]["id"])
        for r in load_jsonl(PAIRS_PATH)
    }
    if frozen_keys != input_keys:
        print("ABORT: AI input pairs diverge from the frozen blinded pair set.")
        return 2

    pairs = load_jsonl(PAIRS_PATH)
    labels = {
        (item["query_id"], item["paper_id"], item["constraint_id"]): item
        for item in load_jsonl(LABELS_PATH)
    }

    api = args.api
    base_url = args.base_url or settings.ollama_base_url
    max_tokens = args.max_tokens
    api_key = os.getenv(args.api_key_env) if args.api_key_env else None
    if api == "openai":
        if not api_key:
            print("ABORT: set --api-key-env to the name of the env var holding the gateway key.")
            return 2
        # A gateway model has no Ollama digest; record the endpoint+model as the
        # digest proxy and mark the run as a deviation from the frozen config.
        digest = f"gateway:{base_url.split('//')[-1]}:{model}"
    run_name = "mock" if args.mock else f"{api}_{model}".replace(":", "_").replace("/", "_")
    run_name = args.run_name or run_name
    think = {"default": None, "off": False}[args.think]
    if api == "ollama" and not args.mock:
        digest = installed_digest(settings.ollama_base_url, model) or digest
    out_dir = ART / "benchmark" / run_name
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = out_dir / "responses.jsonl"
    cache = {} if args.fresh else load_cache(cache_path)

    transport = httpx.MockTransport(mock_handler) if args.mock else None
    records_out: list[dict] = []
    latencies: list[float] = []
    eval_tokens: list[int] = []

    client_ctx = (
        httpx.Client(transport=transport)
        if transport
        else httpx.Client(follow_redirects=True)
    )
    with client_ctx as client:
        for record in pairs:
            request = build_request(record)
            prompt = render_b4_abs_prompt(request)
            prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            entry: dict = {
                "prompt_sha256": prompt_hash,
                "model": "mock" if args.mock else model,
                "model_digest": digest,
                "query_id": record["query_id"],
                "paper_id": record["paper_id"],
                "constraint_id": record["constraint"]["id"],
                "constraint_kind": record["constraint"]["kind"],
                "deterministic": record["constraint"].get("deterministic", False),
            }
            cached = cache.get(prompt_hash)
            if cached is not None and not args.fresh and cached.get("json_valid"):
                # Cache reuse only for parseable responses: empty/truncated
                # entries (reasoning budget exhaustion) are re-asked.
                entry.update(cached)
            else:
                if api == "openai":
                    envelope, latency, eval_count, error = call_openai(
                        client,
                        base_url,
                        api_key or "",
                        model,
                        prompt,
                        temperature=settings.ollama_temperature,
                        max_tokens=max_tokens,
                    )
                else:
                    envelope, latency, eval_count, error = call_ollama(
                        client, settings.ollama_base_url, model, prompt, settings, think
                    )
                entry.update({
                    "latency_ms": round(latency, 1),
                    "eval_count": eval_count,
                    "error": error,
                    "raw_text": envelope["raw_text"] if envelope else None,
                    "parsed": None,
                    "json_valid": False,
                })
                if envelope is not None:
                    try:
                        parsed = AbstractVerificationResponse.model_validate(
                            json.loads(envelope["raw_text"])
                        )
                        parsed = sanitize_b4_abs_response(parsed, request)
                        entry["parsed"] = parsed.model_dump(mode="json")
                        entry["json_valid"] = True
                    except (ValueError, TypeError, json.JSONDecodeError) as exc:
                        entry["error"] = f"parse/reject: {exc}"
                cache[prompt_hash] = entry
            human = labels.get((record["query_id"], record["paper_id"], record["constraint"]["id"]))
            entry["human_state"] = human["state"] if human else None
            entry["human_topical_grade"] = human["topical_grade"] if human else None
            records_out.append(entry)
            latencies.append(entry.get("latency_ms") or 0.0)
            if entry.get("eval_count"):
                eval_tokens.append(entry["eval_count"])

    # Persist the raw cache first: even a crash must never lose model calls.
    with cache_path.open("w", encoding="utf-8") as handle:
        for entry in records_out:
            handle.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")

    summary = summarize(records_out, latencies, eval_tokens, model, digest)
    summary["api"] = api
    summary["think"] = args.think if api == "ollama" else None
    summary["num_ctx"] = settings.ollama_num_ctx
    summary["num_predict"] = settings.ollama_num_predict
    if api == "openai":
        summary["deviation_note"] = (
            "TEMPORARY DEVIATION from the frozen local-model config: benchmarked "
            f"via OpenAI-compatible gateway {base_url} (max_tokens={max_tokens}) "
            "because no local Ollama is installed on this machine. The frozen "
            "qwen3.5:4b Ollama benchmark must still be run before any final "
            "reliability claim that names the local model."
        )
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


def summarize(
    records: list[dict],
    latencies: list[float],
    eval_tokens: list[int],
    model: str,
    digest: str,
) -> dict:
    judged = [r for r in records if r.get("parsed")]
    total = len(records)
    json_valid = sum(1 for r in records if r.get("json_valid"))
    model_state = lambda r: r["parsed"]["decisions"][0]["state"]
    state_matches = sum(1 for r in judged if model_state(r) == r.get("human_state"))
    unknown = sum(1 for r in judged if model_state(r) == "unknown")

    raw_assertions = []
    for r in judged:
        if r.get("deterministic"):
            continue
        try:
            raw_state = json.loads(r["raw_text"])["decisions"][0]["state"]
        except (TypeError, KeyError, IndexError, json.JSONDecodeError):
            continue
        if raw_state in ASSERTED_STATES:
            raw_assertions.append((r, raw_state))
    # Count assertions before invalid quotes are downgraded by sanitization.
    locator_valid = sum(
        1 for r, raw_state in raw_assertions if model_state(r) == raw_state
    )

    confusion: Counter[str] = Counter()
    for r in judged:
        confusion[f"{r.get('human_state') or 'missing'}->{model_state(r)}"] += 1

    # Violation metrics: exploratory only (one violated dev pair).
    exclusion = [r for r in judged if r.get("constraint_kind") == "exclusion"]
    tp = sum(1 for r in exclusion if model_state(r) == "violated" and r.get("human_state") == "violated")
    model_violated = sum(1 for r in exclusion if model_state(r) == "violated")
    human_violated = sum(1 for r in exclusion if r.get("human_state") == "violated")

    topical_exact = 0
    topical_abs_err = 0.0
    topical_n = 0
    for r in judged:
        model_grade = r["parsed"].get("topical_grade")
        human_grade = r.get("human_topical_grade")
        if model_grade is not None and human_grade is not None:
            topical_n += 1
            topical_exact += int(model_grade == human_grade)
            topical_abs_err += abs(int(model_grade) - int(human_grade))

    json_validity = json_valid / total if total else 0.0
    state_accuracy = state_matches / len(judged) if judged else 0.0
    unknown_rate = unknown / len(judged) if judged else 1.0
    locator_validity = locator_valid / len(raw_assertions) if raw_assertions else None
    semantic = [r for r in judged if not r.get("deterministic")]
    semantic_accuracy = (
        sum(model_state(r) == r.get("human_state") for r in semantic) / len(semantic)
        if semantic else None
    )

    gate = "GO"
    reasons: list[str] = []
    if json_validity < GATE_THRESHOLDS["json_validity_min"]:
        gate = "NARROW"
        reasons.append("json validity below threshold")
    if state_accuracy < GATE_THRESHOLDS["state_accuracy_min"]:
        reasons.append("state accuracy below threshold")
    if locator_validity is not None and locator_validity < GATE_THRESHOLDS["asserted_locator_validity_min"]:
        reasons.append("asserted locator validity below threshold")
    if unknown_rate > GATE_THRESHOLDS["unknown_rate_max"]:
        reasons.append("unknown rate above threshold")
    if reasons:
        gate = "NARROW"
    if state_accuracy < 0.5:
        gate = "NO-GO"
        reasons.append("semantic verification unusable")

    return {
        "model": model,
        "model_digest": digest,
        "pairs": total,
        "json_validity": round(json_validity, 3),
        "state_accuracy": round(state_accuracy, 3),
        "unknown_rate": round(unknown_rate, 3),
        "asserted_state_count": len(raw_assertions),
        "semantic_state_accuracy": round(semantic_accuracy, 3) if semantic_accuracy is not None else None,
        "metadata_input_omitted": True,
        "asserted_locator_validity": (
            round(locator_validity, 3) if locator_validity is not None else None
        ),
        "state_confusion": dict(sorted(confusion.items())),
        "violation_precision": (
            round(tp / model_violated, 3) if model_violated else None
        ),
        "violation_recall": (
            round(tp / human_violated, 3) if human_violated else None
        ),
        "violation_caveat": "exploratory: the dev set contains a single violated pair",
        "topical_exact_agreement": (
            round(topical_exact / topical_n, 3) if topical_n else None
        ),
        "topical_mean_abs_error": (
            round(topical_abs_err / topical_n, 3) if topical_n else None
        ),
        "latency_ms_mean": round(statistics.mean(latencies), 1) if latencies else None,
        "latency_ms_p50": round(statistics.median(latencies), 1) if latencies else None,
        "eval_tokens_total": sum(eval_tokens),
        "gate_thresholds": GATE_THRESHOLDS,
        "gate_decision": gate,
        "gate_reasons": reasons,
        "single_annotator_caveat": (
            "labels were generated by one AI annotator and reviewed by the owner; "
            "accuracy is agreement with those labels, not human ground truth"
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="T10 local-model reliability benchmark")
    parser.add_argument("--model", default=None, help="Override OLLAMA_MODEL or gateway model")
    parser.add_argument("--api", choices=["ollama", "openai"], default="ollama",
                        help="ollama (default) or OpenAI-compatible gateway")
    parser.add_argument("--base-url", default=None,
                        help="Gateway base URL for --api openai (e.g. http://host:8401/v1)")
    parser.add_argument("--api-key-env", default="GATEWAY_8401_API_KEY",
                        help="Name of the env var holding the gateway API key")
    parser.add_argument("--max-tokens", type=int, default=1500,
                        help="max_tokens for gateway mode (reasoning models need headroom)")
    parser.add_argument("--think", choices=["default", "off"], default="off",
                        help="'default' sends the literal frozen request without a think flag")
    parser.add_argument("--run-name", default=None,
                        help="output folder under artifacts/dev/benchmark/")
    parser.add_argument("--num-ctx", type=int, default=4096, help="frozen value: 4096")
    parser.add_argument("--num-predict", type=int, default=768, help="frozen value: 768")
    parser.add_argument("--fresh", action="store_true", help="Re-ask the model, ignoring cache")
    parser.add_argument("--mock", action="store_true", help="Offline self-test via mocked transport")
    args = parser.parse_args()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
