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
