"""Tests for relevance corpus splitting and Naive Bayes baseline."""

import json

import pytest

from src.nlp.relevance import (
    RelevanceNaiveBayes,
    evaluate_relevance_model,
    split_relevance_records,
    validate_relevance_splits,
    predict_relevance_records,
)


def _example(doc_id: str, label: str, text: str) -> dict:
    return {
        "doc_id": doc_id,
        "source": "PubMed",
        "source_id": doc_id,
        "text": text,
        "title": text,
        "label": label,
        "annotation_method": "human_review",
    }


def test_relevance_split_keeps_document_and_identical_text_groups_together() -> None:
    records = [
        _example("doc-1", "relevant", "glioblastoma MRI research"),
        _example("doc-1", "relevant", "glioblastoma MRI research followup"),
        _example("doc-2", "not_relevant", "cooking recipe and nutrition"),
        _example("doc-3", "relevant", "brain tumor imaging"),
        _example("doc-4", "not_relevant", "gardening and flowers"),
        _example("doc-5", "relevant", "glioma radiology research"),
        _example("doc-6", "not_relevant", "football match results"),
        _example("doc-7", "not_relevant", "travel and hotels"),
        _example("doc-8", "relevant", "MRI segmentation for brain tumors"),
        _example("doc-9", "not_relevant", "cooking recipes for dinner"),
    ]
    records.append(_example("doc-10", "not_relevant", "gardening and flowers"))

    split, report = split_relevance_records(
        records, train_ratio=0.6, validation_ratio=0.2, test_ratio=0.2, seed=7
    )
    assignments = {}
    for item in split:
        assignments.setdefault(item["doc_id"], set()).add(item["split"])
    assert all(len(values) == 1 for values in assignments.values())
    duplicate_text_splits = {
        item["split"] for item in split if item["text"] == "gardening and flowers"
    }
    assert len(duplicate_text_splits) == 1
    assert report["valid"] is True
    assert all(report["record_counts"][name] for name in ("train", "validation", "test"))


def test_relevance_split_requires_human_review_and_three_groups() -> None:
    unreviewed = _example("doc-1", "relevant", "text")
    unreviewed.pop("annotation_method")
    with pytest.raises(ValueError, match="human_review"):
        split_relevance_records([unreviewed])
    with pytest.raises(ValueError, match="three independent"):
        split_relevance_records([
            _example("doc-1", "relevant", "one"),
            _example("doc-2", "not_relevant", "two"),
        ])


def test_relevance_model_fits_predicts_and_round_trips(tmp_path) -> None:
    training = [
        _example("1", "relevant", "glioblastoma brain tumor MRI imaging"),
        _example("2", "relevant", "glioma radiology brain segmentation"),
        _example("3", "not_relevant", "cooking recipes kitchen ingredients"),
        _example("4", "not_relevant", "football match sports team"),
    ]
    model = RelevanceNaiveBayes().fit(training)
    assert model.predict("glioblastoma MRI brain tumor") == "relevant"
    assert model.predict("cooking ingredients kitchen") == "not_relevant"
    path = tmp_path / "relevance-model.json"
    model.save(path)
    loaded = RelevanceNaiveBayes.load(path)
    assert loaded.predict("glioblastoma MRI") == "relevant"
    assert json.loads(path.read_text(encoding="utf-8"))["model_type"] == (
        "multinomial-naive-bayes-relevance"
    )


def test_relevance_model_requires_both_classes_and_human_labels() -> None:
    with pytest.raises(ValueError, match="both relevance classes"):
        RelevanceNaiveBayes().fit([
            _example("1", "relevant", "glioblastoma MRI")
        ])
    invalid = _example("1", "relevant", "glioblastoma MRI")
    invalid["annotation_method"] = "synthetic"
    with pytest.raises(ValueError, match="human-reviewed"):
        RelevanceNaiveBayes().fit([
            invalid,
            _example("2", "not_relevant", "cooking recipe"),
        ])


def test_relevance_evaluation_reports_per_class_metrics() -> None:
    training = [
        _example("1", "relevant", "glioblastoma brain tumor MRI"),
        _example("2", "relevant", "glioma radiology segmentation"),
        _example("3", "not_relevant", "cooking recipe ingredients"),
        _example("4", "not_relevant", "football sports match"),
    ]
    test = [
        _example("5", "relevant", "glioblastoma MRI research"),
        _example("6", "not_relevant", "cooking dinner recipe"),
    ]
    metrics = evaluate_relevance_model(RelevanceNaiveBayes().fit(training), test)
    assert metrics["examples"] == 2
    assert metrics["accuracy"] == 1.0
    assert metrics["per_class"]["relevant"]["f1"] == 1.0



def test_relevance_split_validator_detects_document_leakage() -> None:
    records = [
        {**_example("doc-1", "relevant", "shared research text"), "split": "train"},
        {**_example("doc-1", "relevant", "another passage"), "split": "test"},
        {**_example("doc-3", "not_relevant", "other text"), "split": "validation"},
    ]
    report = validate_relevance_splits(records)
    assert report["valid"] is False
    assert any("doc-1" in error for error in report["errors"])



def test_predict_relevance_records_adds_scores_without_mutating_inputs() -> None:
    model = RelevanceNaiveBayes().fit([
        _example("1", "relevant", "glioblastoma brain tumor MRI"),
        _example("2", "relevant", "glioma radiology imaging"),
        _example("3", "not_relevant", "cooking recipe kitchen"),
        _example("4", "not_relevant", "football match sports"),
    ])
    records = [{
        "source": "PubMed",
        "source_id": "123",
        "title": "Glioblastoma MRI",
        "text": "Brain tumor imaging research.",
    }]
    enriched = predict_relevance_records(model, records)
    assert "ml_relevance_prediction" not in records[0]
    assert enriched[0]["ml_relevance_prediction"] == "relevant"
    assert enriched[0]["ml_relevance_score"] > 0.5
    assert set(enriched[0]["ml_relevance_scores"]) == {"relevant", "not_relevant"}
