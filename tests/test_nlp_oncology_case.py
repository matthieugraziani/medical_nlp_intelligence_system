"""Smoke tests using a synthetic oncology case."""

from pathlib import Path

from src.nlp import MedicalNLP
from src.nlp.corpus import validate_records
from src.nlp.evaluation import evaluate, load_jsonl


DATASET = Path(__file__).parents[1] / "data" / "annotations" / "demo_oncology_case.jsonl"


def test_oncology_case_fixture_has_valid_annotations() -> None:
    examples = load_jsonl(DATASET)
    report = validate_records(examples)
    assert report["valid"] is True
    assert report["records"] == 3


def test_oncology_case_pipeline_extracts_expected_entities() -> None:
    examples = load_jsonl(DATASET)
    pipeline = MedicalNLP()
    for example in examples:
        predicted = {(item.concept_id, item.start, item.end) for item in pipeline.extract_mentions(example["text"])}
        expected = {(item["concept_id"], item["start"], item["end"]) for item in example["entities"]}
        assert expected <= predicted


def test_oncology_case_pipeline_detects_relevant_topics() -> None:
    examples = load_jsonl(DATASET)
    pipeline = MedicalNLP()
    for example in examples:
        predicted = {item.topic for item in pipeline.classify_topics(example["text"])}
        assert set(example["topics"]) <= predicted


def test_oncology_case_evaluation_runs() -> None:
    examples = load_jsonl(DATASET)
    report = evaluate(examples)
    assert report["examples"] == 3
    assert report["entities"]["recall"] == 1.0
    assert report["topics"]["micro"]["recall"] == 1.0
