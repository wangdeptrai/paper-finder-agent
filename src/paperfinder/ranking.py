from __future__ import annotations

import math
import re
from collections import defaultdict

from .schemas import EvidenceState, Paper


def _title_key(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", title.lower())


def _doi_key(doi: str | None) -> str | None:
    if not doi:
        return None
    return doi.strip().lower().removeprefix("https://doi.org/").removeprefix("doi:")


def _is_preprint_doi(doi: str) -> bool:
    return doi.startswith("10.48550/")


def _same_work(left: Paper, right: Paper) -> bool:
    """Conservative identity: equal DOI, or equal title without conflicting data.

    Two records with the same title merge only when their years are within one
    and their DOIs do not contradict each other (one is missing, or one is the
    arXiv preprint DOI).
    """

    left_doi, right_doi = _doi_key(left.doi), _doi_key(right.doi)
    if left_doi and right_doi and left_doi == right_doi:
        return True
    title = _title_key(left.title)
    if not title or title != _title_key(right.title):
        return False
    if left.year and right.year and abs(left.year - right.year) > 1:
        return False
    if not left_doi or not right_doi:
        return True
    return _is_preprint_doi(left_doi) or _is_preprint_doi(right_doi)


def fuse_ranks(paper_lists: list[list[Paper]], rrf_k: int = 60) -> list[Paper]:
    merged: list[Paper] = []
    scores: list[float] = []
    by_title: defaultdict[str, list[int]] = defaultdict(list)
    by_doi: dict[str, int] = {}
    for papers in paper_lists:
        for paper in papers:
            doi = _doi_key(paper.doi)
            index = by_doi.get(doi) if doi else None
            if index is None:
                index = next(
                    (i for i in by_title[_title_key(paper.title)] if _same_work(merged[i], paper)),
                    None,
                )
            if index is None:
                index = len(merged)
                merged.append(paper.model_copy(deep=True))
                scores.append(0.0)
                by_title[_title_key(paper.title)].append(index)
            else:
                target = merged[index]
                target.source_ids.update(paper.source_ids)
                target.source_ranks.update(paper.source_ranks)
                target.authors = target.authors or paper.authors
                target.abstract = target.abstract or paper.abstract
                target.venue = target.venue or paper.venue
                target.year = target.year or paper.year
                target.url = target.url or paper.url
                target.doi = target.doi or paper.doi
                target.doctype = target.doctype or paper.doctype
                target.citation_count = target.citation_count or paper.citation_count
                if paper.fulltext and not (target.fulltext and target.fulltext.tei_available):
                    target.fulltext = paper.fulltext
            if doi:
                by_doi.setdefault(doi, index)
            for rank in paper.source_ranks.values():
                scores[index] += 1.0 / (rrf_k + rank)
    for paper, score in zip(merged, scores, strict=True):
        paper.rrf_score = score
    return sorted(merged, key=lambda p: (-p.rrf_score, p.title.lower()))


_SURVEY_INTENT = re.compile(r"\bsurveys?\b", re.IGNORECASE)
_DOCTYPE_REVIEW = re.compile(r"^(review|book|book-chapter|monograph|reports?)$", re.IGNORECASE)


def apply_retrieval_priors(papers: list[Paper], query: str) -> list[Paper]:
    """Exploratory rerank heuristics, applied in place.

    Three verifier-free signals, all deliberately weak:

    1. Lexical title/abstract overlap with the topical query, folded into
       the RRF score at small weight.
    2. A log-scaled citation-count tiebreaker (OpenAlex ``cited_by_count``),
       capped well below one RRF unit; citation count is not a quality proof.
    3. A survey-doctype retrieval penalty when the query is not itself asking
       for surveys: keyword search on method-oriented queries attracts domain
       reviews that share the topic words without sharing the task (observed
       on test-neg-01 — "for literature reviews" pulls in unrelated
       systematic reviews). The guard checks the STRIPPED topical clause, so
       "excluding surveys" queries keep the penalty (it aligns with their
       exclusion). A ranking prior only — never an exclusion certificate.
    """

    words = set(re.findall(r"[a-z0-9]+", query.lower()))
    surveys_wanted = bool(_SURVEY_INTENT.search(query or ""))
    from .query_plan import paper_title_is_survey

    for paper in papers:
        text = " ".join(filter(None, (paper.title, paper.abstract))).lower()
        paper_words = set(re.findall(r"[a-z0-9]+", text))
        if words and paper_words:
            overlap = len(words & paper_words) / len(words)
            paper.rrf_score += 0.2 * overlap * (1.0 / 61.0) * 10.0  # ≤ ~0.033 RRF-equivalent
        if paper.citation_count:
            paper.rrf_score += min(math.log10(1 + paper.citation_count) / 10.0 * 0.01, 0.003)
        if not surveys_wanted and (
            (paper.doctype and _DOCTYPE_REVIEW.match(paper.doctype))
            or paper_title_is_survey(paper.title)
        ):
            paper.rrf_score -= 0.01
    return sorted(papers, key=lambda p: (-p.rrf_score, p.title.lower()))


def rank_with_certificates(papers: list[Paper]) -> list[Paper]:
    """Certificate-aware ranking (V5 §6.5).

    Confirmed violations are hard-penalized below all non-violated papers.
    Supported positives add a bonus. UNKNOWN/NO_VIOLATION_FOUND never earns
    the bonus: absence of a hit is never promoted as verified satisfaction.
    """

    def sort_key(paper: Paper) -> tuple[int, int, float, str]:
        violated = any(
            certificate.state == EvidenceState.VIOLATED
            for certificate in paper.certificates
        )
        supported = sum(
            1
            for certificate in paper.certificates
            if certificate.state == EvidenceState.SUPPORTED
        )
        # Papers without topical grades fall back to rrf-only ordering.
        grade = paper.topical_grade if paper.topical_grade is not None else 0
        return (
            1 if violated else 0,
            -supported,
            -grade,
            -paper.rrf_score,
            paper.title.lower(),
        )

    return sorted(papers, key=sort_key)

