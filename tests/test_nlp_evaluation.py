"""Tests for annotated-dataset loading and NLP evaluation metrics."""

import json

import pytest

from src.nlp.evaluation import evaluate, load_jsonl


def test_demo_dataset_loads_and_returns_metric_report() -> None:
    examples = load_jsonl("data/annotations/demo_gold.jsonl")

    report = evaluate(examples)

    assert report["examples"] == 6
    assert set(report["entities"]) == {
        "true_positives", "false_positives", "false_negatives", "precision", "recall", "f1"
    }
    assert "micro" in report["topics"]
    assert "per_topic" in report["topics"]


def test_invalid_entity_offsets_are_rejected(tmp_path) -> None:
    dataset = tmp_path / "invalid.jsonl"
    dataset.write_text(
        json.dumps({
            "text": "IRM",
            "entities": [{"concept_id": "magnetic_resonance_imaging", "start": 0, "end": 10}],
            "topics": [],
        }),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="offsets are out of range"):
        load_jsonl(dataset)


def test_empty_dataset_is_rejected(tmp_path) -> None:
    dataset = tmp_path / "empty.jsonl"
    dataset.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="empty"):
        load_jsonl(dataset)
