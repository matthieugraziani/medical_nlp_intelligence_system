"""Offline tests for incremental medical-watch persistence."""

import pytest

from src.sources.watch_store import MedicalWatchStore


def sample_record(status: str = "RECRUITING") -> dict[str, str]:
    return {
        "source": "ClinicalTrials.gov",
        "source_id": "NCT00000001",
        "title": "Synthetic glioblastoma study",
        "status": status,
        "url": "https://clinicaltrials.gov/study/NCT00000001",
    }


def test_store_detects_new_unchanged_and_updated_records(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")

    first = store.ingest([sample_record()])
    second = store.ingest([sample_record()])
    third = store.ingest([sample_record("COMPLETED")])

    assert first["counts"] == {"new": 1, "updated": 0, "unchanged": 0}
    assert first["events"][0]["change"] == "new"
    assert second["counts"] == {"new": 0, "updated": 0, "unchanged": 1}
    assert second["events"] == []
    assert third["counts"] == {"new": 0, "updated": 1, "unchanged": 0}
    assert third["events"][0]["change"] == "updated"
    assert store.count() == 1


def test_store_rejects_records_without_source_identity(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")

    with pytest.raises(ValueError, match="source and source_id"):
        store.ingest([{"title": "Incomplete record"}])


def test_store_persists_records_between_instances(tmp_path) -> None:
    database = tmp_path / "watch.sqlite3"
    MedicalWatchStore(database).ingest([sample_record()])

    reopened = MedicalWatchStore(database)

    assert reopened.count() == 1
    assert reopened.ingest([sample_record()])["counts"]["unchanged"] == 1
