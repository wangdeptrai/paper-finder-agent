from __future__ import annotations

import re

from .schemas import Constraint, ConstraintKind, QueryPlan

_YEAR = re.compile(r"\b(?:since|after|from)\s+(19\d{2}|20\d{2})\b", re.IGNORECASE)
_EXCLUSION = re.compile(
    r"\b(?:excluding|without|not using|that do not use|no)\s+(.+?)(?:[.;]|$)",
    re.IGNORECASE,
)

# Deterministic survey-type lexicon (research brief P1): matches the exclusion
# predicates whose violation can be decided from provider metadata.
_SURVEY_LEXICON = re.compile(
    r"\b(survey|surveys|systematic review|literature review|scoping review|position paper)s?\b",
    re.IGNORECASE,
)

_STRIP_EXCLUSION = re.compile(
    r",?\s*(?:excluding|without|not using|that do not use|that do not require)\b.*",
    re.IGNORECASE,
)


def parse_query(query: str) -> QueryPlan:
    constraints: list[Constraint] = []
    year = _YEAR.search(query)
    if year:
        constraints.append(
            Constraint(
                id="year_after",
                kind=ConstraintKind.METADATA,
                text=f"published from {year.group(1)} onward",
                normalized_predicate=f"year >= {year.group(1)}",
                deterministic=True,
            )
        )
    exclusion = _EXCLUSION.search(query)
    if exclusion:
        phrase = exclusion.group(1).strip()
        constraints.append(
            Constraint(
                id="exclude_1",
                kind=ConstraintKind.EXCLUSION,
                text=f"exclude papers that use {phrase}",
                normalized_predicate=f"NOT uses({phrase})",
            )
        )
    return QueryPlan(original_query=query, topical_intent=query, constraints=constraints)


def survey_exclusion_constraints(plan: QueryPlan) -> list[Constraint]:
    """Exclusion constraints forbidding survey/position-paper doctypes."""

    return [
        constraint
        for constraint in plan.constraints
        if constraint.kind == ConstraintKind.EXCLUSION and _SURVEY_LEXICON.search(constraint.text)
    ]


# Venue aliases for the deterministic venue check. A match supports the
# constraint; a mismatch stays UNKNOWN because providers often report the
# preprint server instead of the publication venue.
_VENUE_ALIASES: dict[str, tuple[str, ...]] = {
    "neurips": (r"neurips", r"neural information processing systems", r"\bnips\b"),
    "emnlp": (r"emnlp", r"empirical methods in natural language processing"),
    "acl": (r"\bacl\b", r"annual meeting of the association for computational linguistics"),
    "naacl": (r"naacl", r"north american chapter of the association for computational"),
    "iclr": (r"iclr", r"international conference on learning representations"),
    "icml": (r"icml", r"international conference on machine learning"),
    "sigir": (r"sigir", r"research and development in information retrieval"),
    "aaai": (r"\baaai\b",),
}


def venue_matches(wanted: str, venue: str | None, doi: str | None) -> bool:
    """True when venue text or DOI carries a recognised marker of ``wanted``."""

    patterns = _VENUE_ALIASES.get(wanted.strip().lower(), (re.escape(wanted.strip()),))
    haystack = " ".join(filter(None, (venue, doi))).lower()
    return any(re.search(pattern, haystack, re.IGNORECASE) for pattern in patterns)


def paper_title_is_survey(title: str) -> bool:
    """Deterministic title-lexicon survey signal (complements provider doctype)."""

    return bool(
        re.search(
            r"\b(survey|systematic review|scoping review|position paper)s?\b",
            title or "",
            re.IGNORECASE,
        )
    )


def retrieval_sub_queries(plan: QueryPlan, max_queries: int = 3) -> list[str]:
    """Deterministic multi-query decomposition (research brief P2).

    The exclusion clause is REMOVED from retrieval text: searching for
    "excluding X" feeds X's vocabulary into the provider's keyword engine and
    attracts the very papers the query forbids (observed on test-neg-01).
    Returns 1-3 sub-queries: the topical clause, then a content-word keyphrase
    variant. No LLM involved (the gateway verifier is not reliable; G6=NARROW).
    """

    text = plan.topical_intent or plan.original_query
    stripped = _STRIP_EXCLUSION.sub(" ", text)
    stripped = re.sub(
        r"\b(?:since|after|from)\s+(?:19\d{2}|20\d{2})\b,?",
        " ",
        stripped,
        flags=re.IGNORECASE,
    )
    stripped = " ".join(stripped.split()).strip(" ,.")
    if not stripped:
        stripped = text

    stopwords = {
        "a", "an", "the", "of", "for", "on", "in", "and", "or", "to", "with",
        "that", "this", "using", "use", "methods", "method", "papers", "paper",
        "studies", "study", "recent", "since", "from", "into", "by",
    }
    words = re.findall(r"[A-Za-z0-9-]+", stripped)
    keyphrase = " ".join(w for w in words if w.lower() not in stopwords)

    ordered: list[str] = []
    for candidate in (stripped, keyphrase):
        if candidate and candidate.lower() not in {q.lower() for q in ordered}:
            ordered.append(candidate)
    return ordered[:max_queries]
