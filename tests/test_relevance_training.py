"""Training-pipeline tests for human relevance classification."""

import json

import pytest

from scripts.train_relevance_model import train_relevance_model


def _item(doc_id, label, text, split):
    return {
        "doc_id": doc_id,
        "source": "PubMed",
        "source_id": doc_id,
        "text": text,
        "label": label,
        "annotation_method": "human_review",
        "split": split,
    }


def test_train_relevance_model_uses_explicit_human_labeled_splits(tmp_path) -> None:
    dataset = tmp_path / "relevance.jsonl"
    rows = [
        _item("1", "relevant", "glioblastoma MRI brain tumor", "train"),
        _item("2", "relevant", "glioma radiology imaging", "train"),
        _item("3", "not_relevant", "cooking recipe kitchen", "train"),
        _item("4", "not_relevant", "football match sports", "train"),
        _item("5", "relevant", "glioblastoma MRI segmentation", "test"),
        _item("6", "not_relevant", "cooking dinner ingredients", "test"),
        _item("7", "relevant", "brain tumor imaging study", "validation"),
    ]
    dataset.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    output = tmp_path / "models" / "relevance.json"
    report = train_relevance_model(dataset, output)
    assert report["training_examples"] == 4
    assert report["validation_examples"] == 1
    assert report["test_examples"] == 2
    assert report["test_metrics"]["accuracy"] == 1.0
    assert output.exists()


def test_train_relevance_model_rejects_split_leakage(tmp_path) -> None:
    dataset = tmp_path / "leaky.jsonl"
    rows = [
        _item("1", "relevant", "same text", "train"),
        _item("1", "relevant", "same text", "test"),
    ]
    dataset.write_text(
        "".join(json.dumps(row) + "\n" for row in rows),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Relevance corpus validation failed"):
        train_relevance_model(dataset, tmp_path / "model.json")
