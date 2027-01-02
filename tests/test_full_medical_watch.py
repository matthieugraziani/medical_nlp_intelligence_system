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
        "scripts.full_medical_watch.load_marketwatch_feeds", lambda: []
    )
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
        "scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: []
    )

    def fake_fetch(url, *, source, theme, limit, **kwargs):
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

    assert report["result_count"] == 2
    assert report["source_status"]["ArXiv"] == "partial"
    assert report["source_status"]["Google Scholar"] == "not_configured"
    assert report["source_status"]["FDA"] == "ok"
    assert report["source_status"]["BOAMP"] == "ok"
    assert report["source_status"]["MarketWatch"] == "not_configured"
    assert any("ArXiv / Computer vision" in key for key in report["source_errors"])
    assert report["source_counts"]["ArXiv"] == 1


def test_full_feed_uses_rss_when_both_structured_apis_fail(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.full_medical_watch.load_marketwatch_feeds", lambda: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RuntimeError("PubMed and ClinicalTrials unavailable")
        ),
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.TECH_SOURCES",
        {"ArXiv": [{"theme": "Medical imaging", "url": "https://example.org/rss"}]},
    )
    monkeypatch.setattr("scripts.full_medical_watch.REG_SOURCES", {})
    monkeypatch.setattr("scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: [])

    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_rss_records",
        lambda url, *, source, theme, limit, **kwargs: [
            {
                "source": source,
                "source_id": "arxiv-1",
                "title": "Glioblastoma MRI",
                "date": "2027-01-01",
                "text": "Synthetic abstract",
                "url": url,
                "metadata": {"theme": theme},
            }
        ],
    )

    report = build_full_medical_feed("glioblastoma")

    assert report["result_count"] == 1
    assert report["source_status"]["PubMed"] == "error"
    assert report["source_status"]["ClinicalTrials.gov"] == "error"
    assert report["source_status"]["ArXiv"] == "ok"


def test_full_feed_fails_when_no_configured_source_succeeds(monkeypatch) -> None:
    import pytest

    monkeypatch.setattr(
        "scripts.full_medical_watch.load_marketwatch_feeds", lambda: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            RuntimeError("API outage")
        ),
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.TECH_SOURCES",
        {"Google Scholar": [{"theme": "Empty", "url": ""}]},
    )
    monkeypatch.setattr("scripts.full_medical_watch.REG_SOURCES", {})
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_boamp_records",
        lambda query, *, limit: (_ for _ in ()).throw(TimeoutError("BOAMP offline")),
    )

    with pytest.raises(RuntimeError, match="All configured medical watch sources failed"):
        build_full_medical_feed("glioblastoma")



def test_full_feed_collects_operator_configured_competitor_feed(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: base_feed(),
    )
    monkeypatch.setattr("scripts.full_medical_watch.TECH_SOURCES", {})
    monkeypatch.setattr("scripts.full_medical_watch.REG_SOURCES", {})
    monkeypatch.setattr("scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: [])
    monkeypatch.setattr(
        "scripts.full_medical_watch.load_marketwatch_feeds",
        lambda: [
            {
                "name": "Example MedTech",
                "url": "https://example.org/company.xml",
                "theme": "Medical imaging",
            }
        ],
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_rss_records",
        lambda url, *, source, theme, limit, **kwargs: [
            {
                "source": source,
                "source_id": "company-update-1",
                "title": "New medical imaging platform",
                "date": "2027-01-01",
                "text": "Public company update",
                "url": url,
                "metadata": {"theme": theme},
            }
        ],
    )

    report = build_full_medical_feed("medical imaging")

    assert report["source_status"]["MarketWatch"] == "ok"
    assert report["source_status"]["Example MedTech"] == "ok"
    assert report["source_counts"]["Example MedTech"] == 1



def test_full_feed_attaches_cross_source_candidate_links(monkeypatch) -> None:
    report = base_feed()
    report["records"] = [
        {
            "source": "PubMed",
            "source_id": "100",
            "title": "Glioblastoma MRI segmentation",
            "text": "Glioblastoma MRI research.",
            "url": "https://pubmed.ncbi.nlm.nih.gov/100/",
            "mentions": [{"concept_id": "glioblastoma"}],
            "priority_score": 80,
            "date": "2026-01-01",
        },
        {
            "source": "ClinicalTrials.gov",
            "source_id": "NCT00000001",
            "title": "Glioblastoma MRI study",
            "text": "Glioblastoma MRI trial.",
            "url": "https://clinicaltrials.gov/study/NCT00000001",
            "mentions": [{"concept_id": "glioblastoma"}],
            "priority_score": 70,
            "date": "2026-02-01",
        },
    ]
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: report,
    )
    monkeypatch.setattr("scripts.full_medical_watch.TECH_SOURCES", {})
    monkeypatch.setattr("scripts.full_medical_watch.REG_SOURCES", {})
    monkeypatch.setattr("scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: [])
    monkeypatch.setattr("scripts.full_medical_watch.load_marketwatch_feeds", lambda: [])

    result = build_full_medical_feed("glioblastoma")

    assert result["records"][0]["related_records"]
    assert result["records"][0]["related_records"][0]["source_id"] == "NCT00000001"



def test_full_feed_defers_unrelated_arxiv_records_without_dropping_them(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.full_medical_watch.load_marketwatch_feeds", lambda: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: base_feed(),
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.TECH_SOURCES",
        {"ArXiv": [{"theme": "Computer vision", "url": "https://example.org/arxiv"}]},
    )
    monkeypatch.setattr("scripts.full_medical_watch.REG_SOURCES", {})
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_rss_records",
        lambda url, *, source, theme, limit, **kwargs: [
            {
                "source": source,
                "source_id": "relevant",
                "title": "Glioblastoma MRI segmentation",
                "text": "Research on glioblastoma MRI.",
                "url": url + "/1",
                "metadata": {"theme": theme},
            },
            {
                "source": source,
                "source_id": "unrelated",
                "title": "Quantum materials",
                "text": "A study of superconductors.",
                "url": url + "/2",
                "metadata": {"theme": theme},
            },
        ],
    )

    report = build_full_medical_feed("glioblastoma AND MRI")

    assert report["result_count"] == 1
    assert report["source_counts"]["ArXiv"] == 1
    assert report["deferred_count"] == 1
    assert report["deferred_records"][0]["source_id"] == "unrelated"
    assert report["deferred_records"][0]["watch_visibility"] == "secondary_review"


def test_full_feed_defers_unrelated_fda_noise_but_keeps_device_safety_notices(monkeypatch) -> None:
    monkeypatch.setattr(
        "scripts.full_medical_watch.load_marketwatch_feeds", lambda: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.build_unified_feed",
        lambda *args, **kwargs: base_feed(),
    )
    monkeypatch.setattr("scripts.full_medical_watch.TECH_SOURCES", {})
    monkeypatch.setattr(
        "scripts.full_medical_watch.REG_SOURCES",
        {"FDA": [{"theme": "FDA", "url": "https://example.org/fda"}]},
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_boamp_records", lambda query, *, limit: []
    )
    monkeypatch.setattr(
        "scripts.full_medical_watch.fetch_rss_records",
        lambda url, *, source, theme, limit, **kwargs: [
            {
                "source": source,
                "source_id": "food-recall",
                "title": "Food recall due to contamination",
                "text": "Recall of contaminated salad products.",
                "url": url + "/food",
                "metadata": {"theme": theme},
            },
            {
                "source": source,
                "source_id": "device-recall",
                "title": "Class II medical device recall",
                "text": "Safety communication for a cardiac pacemaker device.",
                "url": url + "/device",
                "metadata": {"theme": theme},
            },
            {
                "source": source,
                "source_id": "general-news",
                "title": "FDA announces a general public health initiative",
                "text": "A general agency announcement.",
                "url": url + "/news",
                "metadata": {"theme": theme},
            },
        ],
    )

    report = build_full_medical_feed("glioblastoma AND MRI")

    primary_ids = {item["source_id"] for item in report["records"]}
    deferred_ids = {item["source_id"] for item in report["deferred_records"]}
    assert primary_ids == {"device-recall"}
    assert deferred_ids == {"food-recall", "general-news"}
    assert report["excluded_source_counts"]["FDA"] == 2
    assert report["deferred_count"] == 2
