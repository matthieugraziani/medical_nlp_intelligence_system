"""Offline tests for the unified PubMed and ClinicalTrials.gov feed."""

from scripts.unified_medical_watch import build_unified_feed
from src.sources.clinicaltrials import ClinicalTrial
from src.sources.pubmed import PubMedArticle


class FakePubMedClient:
    def __init__(self, *, email=None):
        self.email = email

    def search(self, query, *, retmax):
        assert query == "glioblastoma"
        assert retmax == 4
        return [
            PubMedArticle(
                pmid="100",
                title="Glioblastoma MRI publication",
                abstract="Synthetic publication abstract.",
                authors=("Doe J",),
                journal="Test Journal",
                publication_date="2025-Jan",
                doi="10.1000/demo",
            ),
            PubMedArticle(
                pmid="100",
                title="Duplicate publication",
                abstract="Duplicate",
                authors=(),
                journal="",
                publication_date="2025",
                doi=None,
            ),
        ]


class FakeClinicalTrialsClient:
    def search(self, query, *, page_size, max_results=None):
        assert query == "glioblastoma"
        assert page_size == 5
        return [
            ClinicalTrial(
                nct_id="NCT00000001",
                title="Glioblastoma MRI clinical study",
                status="RECRUITING",
                conditions=("Glioblastoma",),
                interventions=("MRI",),
                phases=("PHASE2",),
                sponsor="Example sponsor",
                start_date="2026-03",
                completion_date="2028-01",
            )
        ]


def test_unified_feed_combines_sources_deduplicates_and_sorts(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.unified_medical_watch.PubMedClient", FakePubMedClient
    )
    monkeypatch.setattr(
        "scripts.unified_medical_watch.ClinicalTrialsClient",
        FakeClinicalTrialsClient,
    )
    report = build_unified_feed("glioblastoma", retmax=4, page_size=5)

    assert report["result_count"] == 2
    assert report["source_counts"] == {
        "PubMed": 1,
        "ClinicalTrials.gov": 1,
    }
    assert report["records"][0]["source"] == "ClinicalTrials.gov"
    assert report["records"][0]["source_id"] == "NCT00000001"
    assert report["records"][0]["metadata"]["status"] == "RECRUITING"
    assert report["records"][1]["source"] == "PubMed"
    assert report["records"][1]["url"].endswith("/100/")
    assert report["records"][1]["metadata"]["doi"] == "10.1000/demo"
    assert report["records"][1]["study_design"] == "unknown"
    assert report["records"][0]["study_design"] == "clinical_trial_registry"
    assert any("not a trained" in item for item in report["limitations"])


def test_unified_feed_rejects_empty_query() -> None:
    import pytest

    with pytest.raises(ValueError, match="must not be empty"):
        build_unified_feed("  ")


def test_unified_feed_keeps_available_source_when_other_source_fails(monkeypatch) -> None:
    class FailingPubMedClient:
        def __init__(self, *, email=None):
            pass

        def search(self, query, *, retmax):
            raise TimeoutError("PubMed temporarily unavailable")

    monkeypatch.setattr(
        "scripts.unified_medical_watch.PubMedClient", FailingPubMedClient
    )
    monkeypatch.setattr(
        "scripts.unified_medical_watch.ClinicalTrialsClient",
        FakeClinicalTrialsClient,
    )

    report = build_unified_feed("glioblastoma", retmax=4, page_size=5)

    assert report["result_count"] == 1
    assert report["source_status"] == {
        "PubMed": "error",
        "ClinicalTrials.gov": "ok",
    }
    assert "TimeoutError" in report["source_errors"]["PubMed"]


def test_unified_feed_fails_when_all_sources_are_unavailable(monkeypatch) -> None:
    import pytest

    class FailingClient:
        def __init__(self, **kwargs):
            pass

        def search(self, *args, **kwargs):
            raise TimeoutError("source unavailable")

    monkeypatch.setattr(
        "scripts.unified_medical_watch.PubMedClient", FailingClient
    )
    monkeypatch.setattr(
        "scripts.unified_medical_watch.ClinicalTrialsClient", FailingClient
    )

    with pytest.raises(RuntimeError, match="All medical watch sources failed"):
        build_unified_feed("glioblastoma")
