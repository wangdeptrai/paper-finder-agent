"""OpenAlex OA full-text access and deterministic TEI passage extraction."""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from lxml import etree

from .config import Settings
from .net import redact
from .schemas import Paper


@dataclass(frozen=True)
class TeiPassage:
    section: str | None
    tei_path: str
    text: str


@dataclass(frozen=True)
class FullTextFetchResult:
    status: str
    source_url: str
    detail: str | None = None
    passages: tuple[TeiPassage, ...] = ()
    bytes_downloaded: int = 0


def openalex_work_id(paper: Paper) -> str | None:
    work_url = paper.source_ids.get("openalex")
    if not work_url:
        return None
    return work_url.rsplit("/", 1)[-1]


def openalex_tei_url(work_id: str) -> str:
    return f"https://content.openalex.org/works/{work_id}.grobid-xml"


def tei_to_passages(xml_bytes: bytes) -> tuple[TeiPassage, ...]:
    """Extract body paragraphs with deterministic XPath locators from TEI XML."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=False)
    root = etree.fromstring(xml_bytes, parser=parser)
    tree = root.getroottree()
    namespace = {"tei": "http://www.tei-c.org/ns/1.0"}
    passages: list[TeiPassage] = []
    for paragraph in root.xpath(".//tei:text/tei:body//tei:p", namespaces=namespace):
        text = " ".join(" ".join(paragraph.itertext()).split())
        if not text:
            continue
        ancestor_divs = paragraph.xpath("ancestor::tei:div", namespaces=namespace)
        section: str | None = None
        if ancestor_divs:
            heads = ancestor_divs[-1].xpath("./tei:head", namespaces=namespace)
            if heads:
                section_text = " ".join(" ".join(heads[0].itertext()).split())
                section = section_text or None
        passages.append(TeiPassage(section=section, tei_path=tree.getpath(paragraph), text=text))
    return tuple(passages)


async def fetch_openalex_tei(
    client: httpx.AsyncClient, settings: Settings, paper: Paper
) -> FullTextFetchResult:
    work_id = openalex_work_id(paper)
    if not work_id:
        return FullTextFetchResult(status="unavailable", source_url="", detail="paper has no OpenAlex work id")
    source_url = openalex_tei_url(work_id)
    if not paper.fulltext or not paper.fulltext.tei_available:
        return FullTextFetchResult(status="unavailable", source_url=source_url, detail="OpenAlex does not advertise TEI")
    if not settings.openalex_api_key:
        return FullTextFetchResult(status="unavailable", source_url=source_url, detail="OPENALEX_API_KEY is required for content API")
    try:
        response = await client.get(
            source_url,
            params={"api_key": settings.openalex_api_key},
            headers={"User-Agent": settings.user_agent, "Accept": "application/xml"},
        )
        if response.status_code in {401, 403, 404}:
            return FullTextFetchResult(status="unavailable", source_url=source_url, detail=f"HTTP {response.status_code}")
        response.raise_for_status()
        passages = tei_to_passages(response.content)
        return FullTextFetchResult(
            status="ok",
            source_url=source_url,
            passages=passages,
            bytes_downloaded=len(response.content),
        )
    except (httpx.HTTPError, etree.XMLSyntaxError) as exc:
        return FullTextFetchResult(status="failed", source_url=source_url, detail=redact(str(exc)))
