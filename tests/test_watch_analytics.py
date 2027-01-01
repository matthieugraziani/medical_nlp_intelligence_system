"""Tests for source-aware medical-watch analytics."""

from src.reporting.watch_analytics import _month_key, build_watch_analytics


def test_month_key_parses_iso_partial_pubmed_and_rss_dates() -> None:
    assert _month_key("2026-03-17") == "2026-03"
    assert _month_key("2026-03") == "2026-03"
    assert _month_key("2025-Jan") == "2025-01"
    assert _month_key("Jan 2025") == "2025-01"
    assert _month_key("Mon, 01 Jan 2027 10:00:00 GMT") == "2027-01"
    assert _month_key("unknown") is None


def test_analytics_group_counts_and_keeps_source_dates_separate() -> None:
    records = [
        {
            "source": "PubMed",
            "date": "2025-Jan",
            "priority_label": "Élevée",
            "study_design_label": "Essai contrôlé randomisé",
            "related_records": [{"source": "ClinicalTrials.gov"}],
        },
        {
            "source": "PubMed",
            "date": "2025-Feb",
            "priority_label": "Modérée",
            "study_design_label": "Type non déterminé",
            "related_records": [],
        },
        {
            "source": "ClinicalTrials.gov",
            "date": "2025-01",
            "priority_label": "Élevée",
            "study_design_label": "Enregistrement d'essai clinique",
        },
    ]

    result = build_watch_analytics(records)

    assert result["total_records"] == 3
    assert result["linked_records"] == 1
    assert result["source_counts"] == {"ClinicalTrials.gov": 1, "PubMed": 2}
    assert result["priority_counts"] == {"Modérée": 1, "Élevée": 2}
    assert result["monthly_by_source"]["PubMed"] == [
        {"month": "2025-01", "count": 1},
        {"month": "2025-02", "count": 1},
    ]
    assert result["monthly_by_source"]["ClinicalTrials.gov"] == [
        {"month": "2025-01", "count": 1}
    ]


def test_analytics_handles_empty_records() -> None:
    result = build_watch_analytics([])
    assert result["total_records"] == 0
    assert result["source_counts"] == {}
    assert result["monthly_by_source"] == {}
