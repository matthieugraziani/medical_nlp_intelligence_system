"""Offline tests for the PubMed-to-NLP analysis workflow."""

from src.nlp.pipeline import MedicalNLPResult, Mention, TopicEvidence
from src.sources.pubmed import PubMedArticle
from scripts.analyze_pubmed import analyze_articles


class FakePubMedClient:
    def __init__(self, *, email=None):
        self.email = email

    def search(self, query, *, retmax):
        assert query == "glioblastoma"
        assert retmax == 3
        return [
            PubMedArticle(
                pmid="12345",
                title="Glioblastoma MRI study",
                abstract="Synthetic abstract for an offline integration test.",
                authors=("Doe J",),
                journal="Test Journal",
                publication_date="2025",
                doi="10.1000/test",
            )
        ]


def test_pubmed_records_are_enriched_with_nlp(monkeypatch) -> None:
    monkeypatch.setattr("scripts.analyze_pubmed.PubMedClient", FakePubMedClient)

    class FakePipeline:
        def analyze(self, text):
            assert text.startswith("Glioblastoma MRI study")
            return MedicalNLPResult(
                normalized_text=text.casefold(),
                mentions=(Mention("C001", "Glioblastoma", "Glioblastoma", 0, 13),),
                topics=(TopicEvidence("imaging", ("MRI",), 1 / 3),),
            )

    monkeypatch.setattr("scripts.analyze_pubmed.MedicalNLP", FakePipeline)
    report = analyze_articles("glioblastoma", retmax=3, email="test@example.org")

    assert report["result_count"] == 1
    article = report["articles"][0]
    assert article["pmid"] == "12345"
    assert article["doi"] == "10.1000/test"
    assert article["mentions"][0]["concept_id"] == "C001"
    assert article["topics"][0]["topic"] == "imaging"
    assert "not a trained" in report["limitations"][0]


def test_pubmed_analysis_handles_no_results(monkeypatch) -> None:
    class EmptyClient:
        def __init__(self, *, email=None):
            pass

        def search(self, query, *, retmax):
            return []

    monkeypatch.setattr("scripts.analyze_pubmed.PubMedClient", EmptyClient)
    report = analyze_articles("glioblastoma")
    assert report["result_count"] == 0
    assert report["articles"] == []
