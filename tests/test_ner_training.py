"""Optional integration tests for the spaCy NER training pipeline."""

import json

import pytest

from src.nlp.ner_training import train_ner_model

spacy = pytest.importorskip("spacy")


def test_train_ner_model_saves_pipeline_and_reports_held_out_metrics(tmp_path) -> None:
    records = [
        {
            "text": "Glioblastoma MRI",
            "entities": [
                {"concept_id": "glioblastoma", "start": 0, "end": 12},
                {"concept_id": "magnetic_resonance_imaging", "start": 13, "end": 16},
            ],
            "topics": ["oncology", "medical_imaging"],
            "doc_id": "train-1",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "Glioblastoma tumor",
            "entities": [{"concept_id": "glioblastoma", "start": 0, "end": 12}],
            "topics": ["oncology"],
            "doc_id": "train-2",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "MRI imaging",
            "entities": [
                {"concept_id": "magnetic_resonance_imaging", "start": 0, "end": 3}
            ],
            "topics": ["medical_imaging"],
            "doc_id": "train-3",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "No finding",
            "entities": [],
            "topics": [],
            "doc_id": "train-4",
            "split": "train",
            "review_status": "adjudicated",
        },
        {
            "text": "Glioblastoma",
            "entities": [{"concept_id": "glioblastoma", "start": 0, "end": 12}],
            "topics": ["oncology"],
            "doc_id": "test-1",
            "split": "test",
            "review_status": "adjudicated",
        },
        {
            "text": "MRI",
            "entities": [
                {"concept_id": "magnetic_resonance_imaging", "start": 0, "end": 3}
            ],
            "topics": ["medical_imaging"],
            "doc_id": "test-2",
            "split": "test",
            "review_status": "adjudicated",
        },
    ]
    dataset = tmp_path / "corpus.jsonl"
    dataset.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in records),
        encoding="utf-8",
    )
    output = tmp_path / "model"

    report = train_ner_model(dataset, output, epochs=1, dropout=0.0)

    assert report["training_examples"] == 4
    assert report["test_metrics"]["examples"] == 2
    assert (output / "meta.json").exists()
    restored = spacy.load(output)
    assert "ner" in restored.pipe_names
