"""Tests for corpus-level training safeguards in the topic classifier CLI."""

import json

import pytest

from scripts.train_topic_model import train_topic_model


def write_dataset(path, *, adjudicated=True):
    records = [
        {
            "text": "glioblastoma oncology",
            "entities": [],
            "topics": ["oncology"],
            "doc_id": "train-1",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "MRI radiology imaging",
            "entities": [],
            "topics": ["medical_imaging"],
            "doc_id": "train-2",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "glioma cancer",
            "entities": [],
            "topics": ["oncology"],
            "doc_id": "test-1",
            "split": "test",
            "review_status": "adjudicated" if adjudicated else "unreviewed",
        },
        {
            "text": "MRI scan",
            "entities": [],
            "topics": ["medical_imaging"],
            "doc_id": "test-2",
            "split": "test",
            "review_status": "adjudicated",
        },
    ]
    path.write_text(
        "".join(json.dumps(item) + "\n" for item in records),
        encoding="utf-8",
    )


def test_topic_training_saves_model_and_uses_held_out_test(tmp_path) -> None:
    dataset = tmp_path / "corpus.jsonl"
    output = tmp_path / "topic-model.json"
    write_dataset(dataset)

    report = train_topic_model(dataset, output)

    assert report["training_examples"] == 2
    assert report["test_metrics"]["examples"] == 2
    assert output.is_file()


def test_topic_training_rejects_unadjudicated_records(tmp_path) -> None:
    dataset = tmp_path / "corpus.jsonl"
    write_dataset(dataset, adjudicated=False)

    with pytest.raises(ValueError, match="not adjudicated"):
        train_topic_model(dataset, tmp_path / "topic-model.json")
