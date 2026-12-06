from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).lower() not in {"0", "false", "no"}


@dataclass(frozen=True)
class Settings:
    semantic_scholar_enabled: bool
    semantic_scholar_api_key: str | None
    openalex_api_key: str | None
    openalex_mailto: str | None
    artifact_dir: Path
    ollama_base_url: str
    ollama_model: str
    request_timeout_s: float = 20.0
    user_agent: str = "paperfinder-research/0.1 (Cazoodle trial task)"
    ollama_num_ctx: int = 4096
    # A multi-constraint answer needs more than the 768 tokens frozen for the
    # single-constraint benchmark, which pins its own value.
    ollama_num_predict: int = 1536
    ollama_temperature: float = 0.0
    ollama_model_digest: str | None = None
    # Optional OpenAI-compatible LLM endpoint (temporary gateway substitution).
    llm_api: str = "ollama"  # "ollama" or "openai"
    llm_base_url: str | None = None
    llm_model: str | None = None
    llm_api_key_env: str | None = None
    llm_max_tokens: int = 1500
    # Corporate TLS interception requires disabling verification; declared per
    # environment, never silently.
    verify_tls: bool = True
    # Matched work: B5-GENERIC and R0-REFINE share every cap below so the O3
    # comparison measures targeting, not resources.
    refine_top_k: int = 5
    max_fulltexts_per_run: int = 4
    max_passages_per_doc: int = 6
    max_passage_chars_per_doc: int = 6000
    max_search_wider_candidates: int = 5
    abstract_verify_top_n: int = 10
    # Full-text inspection has its own caps (budget profile "p1_matched"), so the
    # abstract stage can no longer consume the budget the O3 variants compare.
    max_inspection_calls_per_run: int = 8
    max_inspection_tokens_per_run: int = 8000
    # The frozen REFINE method includes one search-wider round; matched O3 runs
    # switch it off so B5 and R0 differ only in passage targeting.
    search_wider_enabled: bool = True
    # qwen3.5 thinks by default and then spends all of num_predict on reasoning,
    # returning an empty answer. Thinking is therefore disabled explicitly.
    llm_think: bool = False
    llm_timeout_s: float = 180.0
    # "llm" parses queries with the local model (regex fallback); "regex" never
    # calls a model for parsing.
    planner: str = "regex"

    @classmethod
    def from_env(cls) -> Settings:
        root = Path(__file__).resolve().parents[2]
        load_dotenv(root / ".env")
        return cls(
            semantic_scholar_enabled=os.getenv("PAPERFINDER_S2_ENABLED", "true").lower() not in {"0", "false", "no"},
            semantic_scholar_api_key=os.getenv("SEMANTIC_SCHOLAR_API_KEY") or None,
            openalex_api_key=os.getenv("OPENALEX_API_KEY") or None,
            openalex_mailto=os.getenv("OPENALEX_MAILTO") or None,
            artifact_dir=root / "artifacts",
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen3.5:4b"),
            ollama_num_ctx=max(256, int(os.getenv("OLLAMA_NUM_CTX", "4096"))),
            ollama_num_predict=max(64, int(os.getenv("OLLAMA_NUM_PREDICT", "1536"))),
            ollama_temperature=float(os.getenv("OLLAMA_TEMPERATURE", "0")),
            ollama_model_digest=os.getenv("OLLAMA_MODEL_DIGEST") or None,
            refine_top_k=max(1, int(os.getenv("PAPERFINDER_REFINE_TOP_K", "5"))),
            max_fulltexts_per_run=max(1, int(os.getenv("PAPERFINDER_MAX_FULLTEXTS", "4"))),
            max_passages_per_doc=max(1, int(os.getenv("PAPERFINDER_MAX_PASSAGES", "6"))),
            max_passage_chars_per_doc=max(500, int(os.getenv("PAPERFINDER_MAX_PASSAGE_CHARS", "6000"))),
            max_search_wider_candidates=max(1, int(os.getenv("PAPERFINDER_MAX_SEARCH_WIDER", "5"))),
            abstract_verify_top_n=max(1, int(os.getenv("PAPERFINDER_ABSTRACT_TOP_N", "10"))),
            llm_api=os.getenv("PAPERFINDER_LLM_API", "ollama").lower(),
            llm_base_url=os.getenv("PAPERFINDER_LLM_BASE_URL") or None,
            llm_model=os.getenv("PAPERFINDER_LLM_MODEL") or None,
            llm_api_key_env=os.getenv("PAPERFINDER_LLM_API_KEY_ENV") or None,
            llm_max_tokens=max(256, int(os.getenv("PAPERFINDER_LLM_MAX_TOKENS", "1500"))),
            max_inspection_calls_per_run=max(1, int(os.getenv("PAPERFINDER_MAX_INSPECTION_CALLS", "8"))),
            max_inspection_tokens_per_run=max(1000, int(os.getenv("PAPERFINDER_MAX_INSPECTION_TOKENS", "8000"))),
            search_wider_enabled=_flag("PAPERFINDER_SEARCH_WIDER", "true"),
            llm_think=_flag("PAPERFINDER_LLM_THINK", "false"),
            llm_timeout_s=max(10.0, float(os.getenv("PAPERFINDER_LLM_TIMEOUT_S", "180"))),
            planner=os.getenv("PAPERFINDER_PLANNER", "llm").lower(),
            verify_tls=os.getenv("PAPERFINDER_VERIFY_TLS", "true").lower() not in {"0", "false", "no"},
        )

