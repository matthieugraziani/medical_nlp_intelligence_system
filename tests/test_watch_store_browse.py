"""Offline tests for browsing persisted medical-watch records."""

import pytest

from src.sources.watch_store import MedicalWatchStore


def make_record(source: str, source_id: str) -> dict[str, str]:
    return {
        "source": source,
        "source_id": source_id,
        "title": f"Synthetic record {source_id}",
        "url": f"https://example.org/{source_id}",
    }


def test_list_records_returns_records_and_supports_source_filter(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")
    store.ingest(
        [
            make_record("PubMed", "123"),
            make_record("ClinicalTrials.gov", "NCT00000001"),
        ]
    )

    records = store.list_records()
    pubmed_records = store.list_records(source="PubMed")

    assert len(records) == 2
    assert len(pubmed_records) == 1
    assert pubmed_records[0]["source_id"] == "123"
    assert "first_seen" in pubmed_records[0]
    assert "last_seen" in pubmed_records[0]


def test_list_records_validates_limit(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")

    with pytest.raises(ValueError, match="limit"):
        store.list_records(limit=0)
