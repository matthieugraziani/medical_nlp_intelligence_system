"""Offline tests for incremental medical-watch orchestration."""

from scripts.track_medical_watch import build_incremental_report


def test_incremental_report_passes_trial_limit_and_persists_records(
    monkeypatch, tmp_path
) -> None:
    received = {}
    feed = {
        "query": "glioblastoma",
        "result_count": 1,
        "records": [
            {
                "source": "PubMed",
                "source_id": "123",
                "title": "Synthetic publication",
            }
        ],
        "source_status": {"PubMed": "ok", "ClinicalTrials.gov": "ok"},
        "source_errors": {},
        "source_counts": {"PubMed": 1},
        "collection_scope": ["PubMed"],
        "limitations": [],
    }

    def fake_feed(query, **kwargs):
        received.update(kwargs)
        return feed

    monkeypatch.setattr(
        "scripts.track_medical_watch.build_full_medical_feed", fake_feed
    )

    report = build_incremental_report(
        "glioblastoma",
        database=tmp_path / "watch.sqlite3",
        retmax=10,
        page_size=5,
        max_trials=25,
    )

    assert received["max_trials"] == 25
    assert received["rss_limit"] == 20
    assert report["checked_count"] == 1
    assert report["stored_count"] == 1
    assert report["source_status"]["PubMed"] == "ok"
    assert report["source_counts"]["PubMed"] == 1
    assert report["collection_scope"] == ["PubMed"]
    assert report["change_counts"]["new"] == 1
