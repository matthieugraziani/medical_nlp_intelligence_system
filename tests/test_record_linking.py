"""Tests for conservative cross-source candidate record linking."""

import pytest

from src.core.record_linking import link_related_records


def _record(source: str, source_id: str, title: str) -> dict:
    return {
        "source": source,
        "source_id": source_id,
        "title": title,
        "text": "Glioblastoma MRI segmentation research.",
        "url": f"https://example.org/{source_id}",
        "mentions": [
            {"concept_id": "glioblastoma", "label": "Glioblastoma"},
            {"concept_id": "magnetic_resonance_imaging", "label": "MRI"},
        ],
    }


def test_links_cross_source_records_symmetrically() -> None:
    records = [
        _record("PubMed", "100", "Glioblastoma MRI segmentation"),
        _record("ClinicalTrials.gov", "NCT00000001", "Glioblastoma MRI study"),
    ]
    linked = link_related_records(records)
    assert len(linked[0]["related_records"]) == 1
    assert len(linked[1]["related_records"]) == 1
    assert linked[0]["related_records"][0]["source_id"] == "NCT00000001"
    assert linked[1]["related_records"][0]["source_id"] == "100"
    assert linked[0]["related_records"][0]["relation_score"] >= 60


def test_does_not_link_same_source_or_unrelated_concepts() -> None:
    same_source = [
        _record("PubMed", "100", "Glioblastoma MRI"),
        _record("PubMed", "101", "Glioblastoma MRI"),
    ]
    unrelated = [
        _record("PubMed", "100", "Glioblastoma MRI"),
        {
            **_record("ClinicalTrials.gov", "NCT2", "Cardiac ultrasound"),
            "mentions": [{"concept_id": "cardiac_ultrasound"}],
            "text": "Cardiac ultrasound study.",
        },
    ]
    assert link_related_records(same_source)[0]["related_records"] == []
    assert link_related_records(unrelated)[0]["related_records"] == []


def test_limits_number_of_related_records() -> None:
    records = [
        _record("PubMed", "100", "Glioblastoma MRI"),
        _record("ClinicalTrials.gov", "NCT1", "Glioblastoma MRI trial one"),
        _record("ArXiv", "arxiv1", "Glioblastoma MRI method"),
    ]
    linked = link_related_records(records, max_related=1)
    assert len(linked[0]["related_records"]) == 1


def test_rejects_invalid_related_limit() -> None:
    with pytest.raises(ValueError, match="max_related"):
        link_related_records([], max_related=0)
