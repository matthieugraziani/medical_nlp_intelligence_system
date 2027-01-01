"""CLI tests for the incremental medical watch entry point."""

import sys

from scripts import track_medical_watch


def test_cli_accepts_trial_and_rss_limits(monkeypatch, tmp_path) -> None:
    received = {}

    def fake_report(query, **kwargs):
        received.update(kwargs)
        return {
            "query": query,
            "checked_count": 0,
            "stored_count": 0,
            "change_counts": {"new": 0, "updated": 0, "unchanged": 0},
            "events": [],
            "source_status": {},
            "source_errors": {},
            "limitations": [],
        }

    output = tmp_path / "report.json"
    monkeypatch.setattr(track_medical_watch, "build_incremental_report", fake_report)
    monkeypatch.setattr(
        track_medical_watch,
        "send_watch_notifications",
        lambda report: {"slack": {"status": "skipped"}, "email": {"status": "skipped"}},
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "track_medical_watch",
            "glioblastoma",
            "--max-trials",
            "80",
            "--rss-limit",
            "15",
            "--output",
            str(output),
        ],
    )

    assert track_medical_watch.main() == 0
    assert received["max_trials"] == 80
    assert received["rss_limit"] == 15
    assert output.exists()
