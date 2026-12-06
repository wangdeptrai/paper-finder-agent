"""Deterministic, budget-capped passage retrieval over TEI passages (T12)."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from .fulltext import TeiPassage

# Sections where disqualifying implementation detail is most likely to appear.
_SECTION_PRIORITY = (
    "method",
    "approach",
    "data",
    "dataset",
    "experiment",
    "evaluation",
    "ablation",
    "implementation",
    "appendix",
    "limitation",
)

_STOPWORDS = frozenset(
    ["a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into", "is", "it", "its", "of", "on", "or", "that", "the", "their", "this", "to", "use", "used", "using", "we", "which", "with", "without"]
)

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def content_tokens(text: str) -> list[str]:
    return [token for token in tokenize(text) if token not in _STOPWORDS]


def section_priority(section: str | None) -> int:
    """Lower sorts first; len(_SECTION_PRIORITY) means unknown/unprioritized."""

    if not section:
        return len(_SECTION_PRIORITY)
    lowered = section.lower()
    for index, marker in enumerate(_SECTION_PRIORITY):
        if marker in lowered:
            return index
    return len(_SECTION_PRIORITY)


@dataclass(frozen=True)
class RankedPassage:
    passage: TeiPassage
    score: float
    rank: int


def rank_passages(
    passages: tuple[TeiPassage, ...] | list[TeiPassage],
    queries: list[str],
    *,
    max_passages: int,
    max_chars: int,
) -> list[RankedPassage]:
    """Score passages by lexical overlap with the queries, then pack within caps.

    Scoring is lexical only (no model call) and fully deterministic: overlap
    counts, a section-priority bonus, then stable tei_path order. The character
    cap is applied greedily so token ceilings stay identical across variants.
    """

    query_counts = [Counter(content_tokens(query)) for query in queries if query.strip()]
    scored: list[tuple[float, TeiPassage]] = []
    for passage in passages:
        tokens = Counter(tokenize(passage.text))
        score = 0.0
        for query_tokens in query_counts:
            overlap = sum(min(count, tokens[token]) for token, count in query_tokens.items())
            score += overlap / (sum(query_tokens.values()) or 1)
        # Small deterministic bonus so overlapping passages in priority sections
        # win ties; it can never outweigh lexical overlap itself.
        score += 0.1 * (len(_SECTION_PRIORITY) - section_priority(passage.section))
        scored.append((score, passage))
    # Deterministic order: score desc, then section priority asc, then tei_path.
    scored.sort(key=lambda item: (-item[0], section_priority(item[1].section), item[1].tei_path))
    selected: list[RankedPassage] = []
    used_chars = 0
    for rank, (score, passage) in enumerate(scored[: max(0, max_passages)], 1):
        if used_chars + len(passage.text) > max_chars and selected:
            break
        selected.append(RankedPassage(passage=passage, score=score, rank=rank))
        used_chars += len(passage.text)
    return selected
