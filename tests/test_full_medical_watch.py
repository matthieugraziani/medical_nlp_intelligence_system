"""Offline tests for the unified multi-source medical watch feed."""

from scripts.full_medical_watch import build_full_medical_feed


def base_feed():
    return {
        "query": "glioblastoma",
        "result_count": 0,
        "source_counts": {"PubMed": 0, "ClinicalTrials.gov": 0},
        "records": [],
        "source_status": {"PubMed": "ok", "ClinicalTrials.gov": "ok"},
        "source_errors": {},
        "limitations": [],
    }


def test_full_feed_collects_rss_and_reports_partial_source_failures(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: base_feed(),
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.TECH_SOURCES",
        {
            "ArXiv": [
                {"theme": "Medical imaging", "url": "https://example.org/good"},
                {"theme": "Computer vision", "url": "https://example.org/bad"},
            ],
            "Google Scholar": [{"theme": "Empty", "url": ""}],
        },
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.REG_SOURCES",
        {"FDA": [{"theme": "Safety", "url": "https://example.org/fda"}]},
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch._BOAMP_RSS_URL",
        "https://example.org/boamp",
    )

    def fake_fetch(url, *, source, theme, limit):
        if url.endswith("/bad"):
            raise TimeoutError("temporary feed failure")
        return [
            {
                "source": source,
                "source_id": url,
                "title": "Glioblastoma MRI medical update",
                "date": "2027-01-01",
                "text": "Glioblastoma imaging safety alert.",
                "url": url,
                "metadata": {"theme": theme},
            }
        ]

    monkeypatch.setattr("scripts.full_medical_watch.fetch_rss_records", fake_fetch)

    report = build_full_medical_feed("glioblastoma", rss_limit=10)

    assert report["result_count"] == 3
    assert report["source_status"]["ArXiv"] == "partial"
    assert report["source_status"]["Google Scholar"] == "not_configured"
    assert report["source_status"]["FDA"] == "ok"
    assert report["source_status"]["BOAMP"] == "ok"
    assert report["source_status"]["MarketWatch"] == "not_configured"
    assert any("ArXiv / Computer vision" in key for key in report["source_errors"])
    assert report["source_counts"]["ArXiv"] == 1
