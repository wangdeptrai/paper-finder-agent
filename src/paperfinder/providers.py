from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings
from .net import RateLimiter, get_with_retry, http_client, redact
from .schemas import FullTextAvailability, Paper, ProviderStatus

PAGE_SIZE = 20
# A personal Semantic Scholar key allows about one request per second.
_S2_LIMITER = RateLimiter(1.1)


@dataclass
class ProviderResult:
    status: ProviderStatus
    papers: list[Paper]
    raw: dict[str, Any]


def _abstract_from_inverted_index(index: dict[str, list[int]] | None) -> str | None:
    if not index:
        return None
    pairs = [(position, word) for word, positions in index.items() for position in positions]
    return " ".join(word for _, word in sorted(pairs))


async def semantic_scholar_search(
    client: httpx.AsyncClient, settings: Settings, query: str, *, page: int = 1
) -> ProviderResult:
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    headers = {"User-Agent": settings.user_agent}
    if settings.semantic_scholar_api_key:
        headers["x-api-key"] = settings.semantic_scholar_api_key
    params = {
        "query": query,
        "limit": PAGE_SIZE,
        "offset": (page - 1) * PAGE_SIZE,
        "fields": "paperId,title,abstract,year,authors,venue,externalIds,url,publicationTypes,citationCount",
    }
    try:
        response, attempts = await get_with_retry(
            client, url, params=params, headers=headers, limiter=_S2_LIMITER
        )
        if response.status_code == 429:
            guidance = (
                "key configured but rate limited"
                if settings.semantic_scholar_api_key
                else "configure SEMANTIC_SCHOLAR_API_KEY for reliable evaluation"
            )
            return ProviderResult(
                ProviderStatus(
                    provider="semantic_scholar",
                    status="degraded",
                    detail=f"rate limited (HTTP 429) after {attempts} attempts; {guidance}",
                ),
                [],
                {"error": "HTTP 429", "retry_after": response.headers.get("Retry-After")},
            )
        response.raise_for_status()
        payload = response.json()
        papers: list[Paper] = []
        for rank, item in enumerate(payload.get("data", []), 1):
            paper_id = item.get("paperId")
            title = item.get("title")
            if not paper_id or not title:
                continue
            ext = item.get("externalIds") or {}
            papers.append(Paper(
                canonical_id=f"s2:{paper_id}", title=title, year=item.get("year"),
                authors=[a.get("name", "") for a in item.get("authors") or [] if a.get("name")],
                venue=item.get("venue"), abstract=item.get("abstract"), doi=ext.get("DOI"), url=item.get("url"),
                doctype=(item.get("publicationTypes") or [None])[0]
                if item.get("publicationTypes") else None,
                citation_count=item.get("citationCount"),
                source_ids={"semantic_scholar": paper_id}, source_ranks={"semantic_scholar": rank},
            ))
        return ProviderResult(ProviderStatus(provider="semantic_scholar", status="ok", candidates=len(papers)), papers, payload)
    except (httpx.HTTPError, ValueError) as exc:
        return ProviderResult(ProviderStatus(provider="semantic_scholar", status="failed", detail=redact(str(exc))), [], {"error": redact(str(exc))})


async def openalex_search(
    client: httpx.AsyncClient, settings: Settings, query: str, *, page: int = 1
) -> ProviderResult:
    url = "https://api.openalex.org/works"
    params: dict[str, Any] = {
        "search": query,
        "per-page": PAGE_SIZE,
        "page": page,
        "select": "id,doi,title,publication_year,authorships,primary_location,abstract_inverted_index,has_content,open_access,type,type_crossref,cited_by_count",
    }
    if settings.openalex_api_key:
        params["api_key"] = settings.openalex_api_key
    if settings.openalex_mailto:
        params["mailto"] = settings.openalex_mailto
    try:
        response, _attempts = await get_with_retry(
            client, url, params=params, headers={"User-Agent": settings.user_agent}
        )
        response.raise_for_status()
        payload = response.json()
        papers: list[Paper] = []
        for rank, item in enumerate(payload.get("results", []), 1):
            work_id = item.get("id")
            title = item.get("title")
            if not work_id or not title:
                continue
            primary = item.get("primary_location") or {}
            source = primary.get("source") or {}
            has_content = item.get("has_content") or {}
            open_access = item.get("open_access") or {}
            papers.append(Paper(
                canonical_id=f"oa:{work_id.rsplit('/', 1)[-1]}", title=title,
                year=item.get("publication_year"),
                doctype=item.get("type") or item.get("type_crossref"),
                citation_count=item.get("cited_by_count"),
                authors=[((a.get("author") or {}).get("display_name", "")) for a in item.get("authorships") or [] if ((a.get("author") or {}).get("display_name"))],
                venue=source.get("display_name"), abstract=_abstract_from_inverted_index(item.get("abstract_inverted_index")),
                doi=item.get("doi"), url=work_id, source_ids={"openalex": work_id}, source_ranks={"openalex": rank},
                fulltext=FullTextAvailability(
                    source="openalex",
                    tei_available=bool(has_content.get("grobid_xml")),
                    pdf_available=bool(has_content.get("pdf")),
                    oa_url=open_access.get("oa_url"),
                ),
            ))
        return ProviderResult(ProviderStatus(provider="openalex", status="ok", candidates=len(papers)), papers, payload)
    except (httpx.HTTPError, ValueError) as exc:
        return ProviderResult(ProviderStatus(provider="openalex", status="failed", detail=redact(str(exc))), [], {"error": redact(str(exc))})


async def search_all(
    settings: Settings, query: str, *, client: httpx.AsyncClient | None = None, page: int = 1
) -> list[ProviderResult]:
    if client is not None:
        return await _search_all_with(client, settings, query, page)
    async with http_client(settings) as owned:
        return await _search_all_with(owned, settings, query, page)


async def _search_all_with(
    client: httpx.AsyncClient, settings: Settings, query: str, page: int
) -> list[ProviderResult]:
    tasks = [openalex_search(client, settings, query, page=page)]
    if settings.semantic_scholar_enabled:
        tasks.insert(0, semantic_scholar_search(client, settings, query, page=page))
    else:
        tasks.insert(0, asyncio.sleep(0, result=ProviderResult(
            ProviderStatus(provider="semantic_scholar", status="degraded", detail="disabled by PAPERFINDER_S2_ENABLED", candidates=0),
            [], {"disabled": True},
        )))
    return list(await asyncio.gather(*tasks))
