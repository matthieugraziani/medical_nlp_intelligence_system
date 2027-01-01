"""Tests for PubMed XML parsing and search orchestration."""

import xml.etree.ElementTree as ET

import pytest

from src.sources.pubmed import PubMedClient


SEARCH_XML = """<eSearchResult><IdList><Id>123</Id><Id>123</Id><Id>456</Id></IdList></eSearchResult>"""
ARTICLE_XML = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123</PMID><Article><ArticleTitle>Medical AI in oncology</ArticleTitle><PublicationTypeList><PublicationType>Journal Article</PublicationType><PublicationType>Randomized Controlled Trial</PublicationType></PublicationTypeList><Abstract><AbstractText Label="BACKGROUND">A synthetic abstract.</AbstractText></Abstract><AuthorList><Author><ForeName>Jane</ForeName><LastName>Doe</LastName></Author></AuthorList><Journal><Title>Journal of Tests</Title><JournalIssue><PubDate><Year>2025</Year><Month>Jan</Month></PubDate></JournalIssue></Journal><ELocationID EIdType="doi">10.1000/example</ELocationID></Article></MedlineCitation></PubmedArticle></PubmedArticleSet>"""


def test_search_parses_metadata_and_deduplicates_ids(monkeypatch) -> None:
    client = PubMedClient()
    responses = iter([ET.fromstring(SEARCH_XML), ET.fromstring(ARTICLE_XML)])
    calls = []

    def fake_fetch(endpoint, params):
        calls.append((endpoint, params))
        return next(responses)

    monkeypatch.setattr(client, "_fetch_xml", fake_fetch)
    records = client.search("medical AI", retmax=5)

    assert len(records) == 1
    assert records[0].pmid == "123"
    assert records[0].title == "Medical AI in oncology"
    assert records[0].abstract == "A synthetic abstract."
    assert records[0].authors == ("Jane Doe",)
    assert records[0].doi == "10.1000/example"
    assert records[0].publication_types == ("Journal Article", "Randomized Controlled Trial")
    assert records[0].publication_date == "2025-Jan"
    assert calls[1][1]["id"] == "123,456"


def test_search_rejects_empty_query() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        PubMedClient().search("   ")


def test_search_rejects_invalid_retmax() -> None:
    with pytest.raises(ValueError, match="retmax"):
        PubMedClient().search("oncology", retmax=0)


def test_search_returns_empty_without_fetch(monkeypatch) -> None:
    client = PubMedClient()
    monkeypatch.setattr(client, "_fetch_xml", lambda endpoint, params: ET.fromstring(SEARCH_XML.replace("<Id>123</Id><Id>123</Id><Id>456</Id>", "")) if endpoint.startswith("esearch") else pytest.fail("efetch should not be called"))
    assert client.search("no results") == []


def test_search_fetches_large_id_lists_in_bounded_batches(monkeypatch) -> None:
    client = PubMedClient()
    identifiers = [str(number) for number in range(1, 202)]
    search_xml = "<eSearchResult><IdList>" + "".join(
        f"<Id>{identifier}</Id>" for identifier in identifiers
    ) + "</IdList></eSearchResult>"
    calls = []

    def fake_fetch(endpoint, params):
        calls.append((endpoint, params))
        if endpoint.startswith("esearch"):
            return ET.fromstring(search_xml)
        return ET.fromstring("<PubmedArticleSet />")

    monkeypatch.setattr(client, "_fetch_xml", fake_fetch)
    assert client.search("oncology", retmax=201) == []

    fetch_calls = [params for endpoint, params in calls if endpoint.startswith("efetch")]
    assert len(fetch_calls) == 2
    assert len(fetch_calls[0]["id"].split(",")) == 200
    assert fetch_calls[1]["id"] == "201"


def test_fetch_xml_rejects_entity_expansion(monkeypatch) -> None:
    from defusedxml.common import EntitiesForbidden

    monkeypatch.setattr(
        "src.sources.pubmed.request_bytes",
        lambda *args, **kwargs: (
            b'<!DOCTYPE foo [<!ENTITY x "boom">]><foo>&x;</foo>'
        ),
    )
    with pytest.raises(EntitiesForbidden):
        PubMedClient()._fetch_xml("https://example.org", {})
