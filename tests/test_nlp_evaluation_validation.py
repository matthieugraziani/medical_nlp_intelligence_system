"""Strict input validation tests for medical NLP evaluation annotations."""
import json

import pytest

from src.nlp.evaluation import load_jsonl


def _load(tmp_path, record):
    path = tmp_path / "annotations.jsonl"
    path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
    return load_jsonl(path)


def _valid_record():
    return {
        "text": "IRM",
        "entities": [
            {
                "concept_id": "magnetic_resonance_imaging",
                "start": 0,
                "end": 3,
            }
        ],
        "topics": ["medical_imaging"],
    }


def test_rejects_boolean_entity_offsets(tmp_path):
    record = _valid_record()
    record["entities"][0]["start"] = False

    with pytest.raises(ValueError, match="offsets are out of range"):
        _load(tmp_path, record)


def test_rejects_unknown_concept_id(tmp_path):
    record = _valid_record()
    record["entities"][0]["concept_id"] = "unknown_concept"

    with pytest.raises(ValueError, match="unknown concept_id"):
        _load(tmp_path, record)


def test_rejects_duplicate_entity_annotations(tmp_path):
    record = _valid_record()
    record["entities"].append(dict(record["entities"][0]))

    with pytest.raises(ValueError, match="duplicate entity annotation"):
        _load(tmp_path, record)


def test_rejects_unknown_topic(tmp_path):
    record = _valid_record()
    record["topics"] = ["made_up_topic"]

    with pytest.raises(ValueError, match="unknown topic"):
        _load(tmp_path, record)


def test_rejects_duplicate_topics(tmp_path):
    record = _valid_record()
    record["topics"] = ["medical_imaging", "medical_imaging"]

    with pytest.raises(ValueError, match="topics must be unique"):
        _load(tmp_path, record)


def test_accepts_known_concepts_and_topics(tmp_path):
    assert len(_load(tmp_path, _valid_record())) == 1
