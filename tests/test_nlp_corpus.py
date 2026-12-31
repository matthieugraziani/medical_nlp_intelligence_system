"""Tests for corpus validation and split leakage checks."""

import json

from src.nlp.corpus import validate_jsonl, validate_records


def _record(text: str, doc_id: str, split: str) -> dict:
    return {
        "text": text,
        "entities": [],
        "topics": [],
        "doc_id": doc_id,
        "split": split,
        "language": "fr",
    }


def test_valid_records_pass_validation() -> None:
    report = validate_records(
        [_record("Un essai clinique.", "doc-1", "train"), _record("IRM cérébrale.", "doc-2", "test")]
    )

    assert report["valid"] is True
    assert report["valid_records"] == 2
    assert report["error_count"] == 0


def test_document_cannot_appear_in_multiple_splits() -> None:
    report = validate_records(
        [_record("Premier passage.", "doc-1", "train"), _record("Second passage.", "doc-1", "test")]
    )

    assert report["valid"] is False
    assert any("multiple splits" in error for error in report["errors"])


def test_identical_text_cannot_cross_splits() -> None:
    report = validate_records(
        [_record("Texte dupliqué.", "doc-1", "train"), _record("Texte dupliqué.", "doc-2", "test")]
    )

    assert report["valid"] is False
    assert any("data leakage" in error for error in report["errors"])


def test_unknown_labels_and_invalid_offsets_are_rejected() -> None:
    report = validate_records(
        [{
            "text": "IRM",
            "entities": [{"concept_id": "unknown", "start": 0, "end": 10}],
            "topics": ["made_up_topic"],
        }]
    )

    assert report["valid"] is False
    assert any("unknown concept_id" in error for error in report["errors"])
    assert any("offsets" in error for error in report["errors"])
    assert any("unknown or invalid topic" in error for error in report["errors"])


def test_jsonl_parser_reports_malformed_lines(tmp_path) -> None:
    path = tmp_path / "corpus.jsonl"
    path.write_text(
        json.dumps(_record("Texte.", "doc-1", "train")) + "\n{broken json\n",
        encoding="utf-8",
    )

    report = validate_jsonl(path)

    assert report["valid"] is False
    assert any("Line 2" in error for error in report["errors"])
