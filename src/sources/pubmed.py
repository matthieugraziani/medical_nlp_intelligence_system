"""Small, dependency-free client for the NCBI PubMed E-utilities API.

The connector retrieves bibliographic metadata and abstracts only. It does not
fetch full-text articles or make clinical recommendations.
"""

from __future__ import annotations

import urllib.parse
from defusedxml import ElementTree as ET
from dataclasses import asdict, dataclass
from typing import Any

from src.sources.http import request_bytes

_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"


@dataclass(frozen=True)
class PubMedArticle:
    """Normalized bibliographic record returned by PubMed."""

    pmid: str
    title: str
    abstract: str
    authors: tuple[str, ...]
    journal: str
    publication_date: str
    doi: str | None
    source: str = "PubMed"
    publication_types: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        result = asdict(self)
        result["authors"] = list(self.authors)
        result["publication_types"] = list(self.publication_types)
        return result


class PubMedClient:
    """Retrieve PubMed records through NCBI E-utilities."""

    def __init__(
        self,
        *,
        email: str | None = None,
        tool: str = "medical-nlp-intelligence-system",
        timeout: float = 20.0,
        max_retries: int = 2,
    ) -> None:
        self.email = email
        self.tool = tool
        self.timeout = timeout
        self.max_retries = max_retries

    def _fetch_xml(self, endpoint: str, params: dict[str, str]) -> ET.Element:
        query = {**params, "tool": self.tool}
        if self.email:
            query["email"] = self.email
        url = _BASE_URL + endpoint + "?" + urllib.parse.urlencode(query)
        content = request_bytes(
            url,
            headers={"User-Agent": self.tool},
            timeout=self.timeout,
            max_retries=self.max_retries,
        )
        return ET.fromstring(content)

    @staticmethod
    def _text(element: ET.Element | None) -> str:
        if element is None:
            return ""
        return " ".join(part.strip() for part in element.itertext() if part.strip())

    @classmethod
    def _parse_article(cls, article: ET.Element) -> PubMedArticle | None:
        pmid = cls._text(article.find(".//PMID"))
        if not pmid:
            return None
        title = cls._text(article.find(".//ArticleTitle"))
        abstract_parts = [cls._text(node) for node in article.findall(".//Abstract/AbstractText")]
        abstract = " ".join(part for part in abstract_parts if part)
        authors: list[str] = []
        for author in article.findall(".//AuthorList/Author"):
            collective = cls._text(author.find("CollectiveName"))
            name = collective or " ".join(
                value for value in (cls._text(author.find("ForeName")), cls._text(author.find("LastName"))) if value
            )
            if name:
                authors.append(name)
        journal = cls._text(article.find(".//Journal/Title"))
        pub_date_node = article.find(".//JournalIssue/PubDate")
        publication_date = "-".join(
            cls._text(pub_date_node.find(tag)) for tag in ("Year", "Month", "Day")
            if pub_date_node is not None and cls._text(pub_date_node.find(tag))
        )
        publication_types = tuple(
            value
            for node in article.findall(".//PublicationTypeList/PublicationType")
            if (value := cls._text(node))
        )
        doi = None
        for identifier in article.findall(".//ELocationID"):
            if identifier.attrib.get("EIdType", "").lower() == "doi":
                doi = cls._text(identifier)
                break
        if doi is None:
            for identifier in article.findall(".//ArticleId"):
                if identifier.attrib.get("IdType", "").lower() == "doi":
                    doi = cls._text(identifier)
                    break
        return PubMedArticle(
            pmid, title, abstract, tuple(authors), journal, publication_date, doi,
            publication_types=publication_types,
        )

    def search(self, query: str, *, retmax: int = 20, sort: str = "date") -> list[PubMedArticle]:
        """Search PubMed and return unique records in the order returned by NCBI."""
        if not query.strip():
            raise ValueError("PubMed query must not be empty")
        if not 1 <= retmax <= 10000:
            raise ValueError("retmax must be between 1 and 10000")
        search_root = self._fetch_xml("esearch.fcgi", {
            "db": "pubmed", "term": query, "retmax": str(retmax), "sort": sort,
            "retmode": "xml",
        })
        ids = list(dict.fromkeys(node.text for node in search_root.findall(".//IdList/Id") if node.text))
        if not ids:
            return []
        records: list[PubMedArticle] = []
        seen: set[str] = set()
        batch_size = 200
        for offset in range(0, len(ids), batch_size):
            batch_ids = ids[offset : offset + batch_size]
            fetch_root = self._fetch_xml(
                "efetch.fcgi",
                {
                    "db": "pubmed",
                    "id": ",".join(batch_ids),
                    "retmode": "xml",
                },
            )
            for node in fetch_root.findall(".//PubmedArticle"):
                record = self._parse_article(node)
                if record and record.pmid not in seen:
                    records.append(record)
                    seen.add(record.pmid)
        return records
