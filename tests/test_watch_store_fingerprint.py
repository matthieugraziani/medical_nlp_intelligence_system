"""Regression tests for stable source-content change detection."""

from src.sources.watch_store import MedicalWatchStore


def test_derived_nlp_changes_do_not_mark_source_record_updated(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")
    base = {
        "source": "ArXiv",
        "source_id": "arxiv:1234.5678",
        "title": "MRI for glioblastoma",
        "text": "A study abstract.",
        "url": "https://arxiv.org/abs/1234.5678",
        "date": "2027-01-02",
    }
    enriched = {
        **base,
        "priority_score": 88,
        "priority_reasons": ["query match"],
        "query_match_status": "exact",
        "query_matched_terms": ["glioblastoma", "mri"],
        "query_missing_terms": [],
        "related_records": [{"source": "PubMed", "source_id": "123"}],
        "mentions": [{"concept_id": "glioblastoma"}],
    }
    changed_analysis = {
        **base,
        "priority_score": 91,
        "priority_reasons": ["updated scoring"],
        "query_match_status": "partial",
        "query_matched_terms": ["glioblastoma"],
        "query_missing_terms": ["mri"],
        "related_records": [],
        "mentions": [{"concept_id": "glioblastoma"}, {"concept_id": "mri"}],
    }

    assert store.ingest([enriched])["counts"]["new"] == 1
    assert store.ingest([changed_analysis])["counts"]["unchanged"] == 1


def test_source_content_change_is_still_detected(tmp_path) -> None:
    store = MedicalWatchStore(tmp_path / "watch.sqlite3")
    record = {
        "source": "PubMed",
        "source_id": "12345678",
        "title": "Original title",
        "text": "Original abstract",
        "url": "https://pubmed.ncbi.nlm.nih.gov/12345678/",
    }
    store.ingest([record])

    changed = {**record, "text": "Corrected abstract"}

    result = store.ingest([changed])

    assert result["counts"]["updated"] == 1
    assert result["events"][0]["change"] == "updated"


def test_legacy_full_payload_hash_is_rebaselined_without_false_update(tmp_path) -> None:
    import hashlib
    import json
    import sqlite3

    database = tmp_path / "legacy.sqlite3"
    record = {
        "source": "HAS",
        "source_id": "has:notice-1",
        "title": "Medical device guidance",
        "text": "Original public notice",
        "priority_score": 70,
        "related_records": [{"source": "PubMed", "source_id": "123"}],
    }
    legacy_payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
    legacy_hash = hashlib.sha256(legacy_payload.encode("utf-8")).hexdigest()

    with sqlite3.connect(database) as connection:
        connection.execute(
            "CREATE TABLE watched_records ("
            "source TEXT NOT NULL, source_id TEXT NOT NULL, payload TEXT NOT NULL, "
            "content_hash TEXT NOT NULL, first_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
            "last_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, "
            "PRIMARY KEY (source, source_id))"
        )
        connection.execute(
            "INSERT INTO watched_records (source, source_id, payload, content_hash) "
            "VALUES (?, ?, ?, ?)",
            (record["source"], record["source_id"], legacy_payload, legacy_hash),
        )

    store = MedicalWatchStore(database)
    next_run_record = {
        **record,
        "priority_score": 82,
        "related_records": [],
    }

    result = store.ingest([next_run_record])

    assert result["counts"]["unchanged"] == 1
    assert result["events"] == []
