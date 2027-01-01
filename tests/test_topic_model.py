"""Offline tests for the trainable multi-label topic model."""

import pytest

from src.nlp.topic_model import TopicNaiveBayes


def training_examples():
    return [
        {"text": "glioblastoma brain tumor oncology", "topics": ["oncology"]},
        {"text": "glioma cancer treatment", "topics": ["oncology", "oncology_treatment"]},
        {"text": "MRI radiology medical imaging", "topics": ["medical_imaging"]},
        {"text": "clinical trial study cohort", "topics": ["clinical_research"]},
        {"text": "device safety adverse event regulation", "topics": ["regulatory_safety"]},
        {"text": "procurement accounting office furniture", "topics": []},
    ]


def test_topic_model_fits_predicts_and_round_trips(tmp_path) -> None:
    model = TopicNaiveBayes().fit(training_examples())

    scores = model.predict_scores("glioblastoma oncology tumor")
    assert scores["oncology"] > scores["regulatory_safety"]
    assert all(0.0 <= score <= 1.0 for score in scores.values())
    assert "oncology" in model.predict_topics("glioblastoma oncology tumor")

    destination = tmp_path / "topic-model.json"
    model.save(destination)
    restored = TopicNaiveBayes.load(destination)

    assert restored.predict_scores("glioblastoma oncology tumor") == scores


def test_topic_model_requires_training_data() -> None:
    with pytest.raises(ValueError, match="cannot be empty"):
        TopicNaiveBayes().fit([])


def test_topic_model_requires_fit_before_prediction() -> None:
    with pytest.raises(RuntimeError, match="not been fitted"):
        TopicNaiveBayes().predict_scores("glioblastoma")


def test_topic_model_rejects_unknown_topics() -> None:
    with pytest.raises(ValueError, match="Unknown topic"):
        TopicNaiveBayes().fit([{"text": "example", "topics": ["unknown"]}])
