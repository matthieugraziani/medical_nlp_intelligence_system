"""Offline tests for grouped, leakage-aware corpus splitting."""

import pytest

from src.nlp.splitting import split_records


def examples():
    return [
        {"text": "Glioblastoma MRI", "entities": [], "topics": ["oncology"], "doc_id": "doc-1"},
        {"text": "Glioblastoma MRI", "entities": [], "topics": ["oncology"], "doc_id": "doc-copy"},
        {"text": "Glioma treatment", "entities": [], "topics": ["oncology"], "doc_id": "doc-2"},
        {"text": "MRI radiology", "entities": [], "topics": ["medical_imaging"], "doc_id": "doc-3"},
        {"text": "Clinical trial", "entities": [], "topics": ["clinical_research"], "doc_id": "doc-4"},
        {"text": "Device safety", "entities": [], "topics": ["regulatory_safety"], "doc_id": "doc-5"},
    ]


def test_split_records_is_deterministic_and_groups_duplicate_text() -> None:
    first, report = split_records(examples(), seed=17)
    second, second_report = split_records(examples(), seed=17)

    assert first == second
    assert report == second_report
    duplicate_splits = {
        record["split"]
        for record in first
        if record["text"] == "Glioblastoma MRI"
    }
    assert len(duplicate_splits) == 1
    assert report["valid"] is True


def test_split_records_rejects_too_few_independent_groups() -> None:
    with pytest.raises(ValueError, match="three independent"):
        split_records(examples()[:2])


def test_split_records_requires_explicit_overwrite_for_existing_splits() -> None:
    records = examples()
    records[0]["split"] = "train"

    with pytest.raises(ValueError, match="already contains split"):
        split_records(records)


def test_split_records_validates_ratios() -> None:
    with pytest.raises(ValueError, match="sum to 1"):
        split_records(examples(), train_ratio=0.7, validation_ratio=0.2, test_ratio=0.2)
