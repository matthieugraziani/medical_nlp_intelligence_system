"""Evaluation utilities for annotated medical NLP datasets.

Entity scoring uses exact concept ID and character-span matches. Topic scoring
uses multi-label micro and macro precision/recall/F1. These metrics describe
a dataset and are not evidence of clinical validity.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

from src.nlp.pipeline import MedicalNLP
from src.nlp.lexicon import MEDICAL_CONCEPTS, TOPIC_TERMS


def _prf(tp: int, fp: int, fn: int) -> dict[str, float | int]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Load annotated examples from JSON Lines, skipping no malformed rows."""
    examples: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                example = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON on line {line_number}: {exc}") from exc
            _validate_example(example, line_number)
            examples.append(example)
    if not examples:
        raise ValueError("The evaluation dataset is empty.")
    return examples


def _validate_example(example: Any, line_number: int) -> None:
    if (
        not isinstance(example, dict)
        or not isinstance(example.get("text"), str)
        or not example["text"].strip()
    ):
        raise ValueError(f"Line {line_number}: each example needs non-empty text.")
    if not isinstance(example.get("entities"), list) or not isinstance(
        example.get("topics"), list
    ):
        raise ValueError(f"Line {line_number}: entities and topics must be lists.")

    text = example["text"]
    seen_entities: set[tuple[str, int, int]] = set()
    for entity in example["entities"]:
        if not isinstance(entity, dict) or not isinstance(entity.get("concept_id"), str):
            raise ValueError(f"Line {line_number}: invalid entity annotation.")
        concept_id = entity["concept_id"]
        if concept_id not in MEDICAL_CONCEPTS:
            raise ValueError(
                f"Line {line_number}: unknown concept_id {concept_id!r}."
            )
        start, end = entity.get("start"), entity.get("end")
        # bool is a subclass of int in Python; offsets must be actual integers.
        if (
            type(start) is not int
            or type(end) is not int
            or not 0 <= start < end <= len(text)
        ):
            raise ValueError(f"Line {line_number}: entity offsets are out of range.")
        key = (concept_id, start, end)
        if key in seen_entities:
            raise ValueError(f"Line {line_number}: duplicate entity annotation {key!r}.")
        seen_entities.add(key)

    topics = example["topics"]
    if not all(isinstance(topic, str) and topic for topic in topics):
        raise ValueError(f"Line {line_number}: topics must contain non-empty strings.")
    if len(topics) != len(set(topics)):
        raise ValueError(f"Line {line_number}: topics must be unique.")
    for topic in topics:
        if topic not in TOPIC_TERMS:
            raise ValueError(f"Line {line_number}: unknown topic {topic!r}.")

def evaluate(examples: Iterable[dict[str, Any]], pipeline: MedicalNLP | None = None) -> dict[str, Any]:
    """Evaluate exact-span entity extraction and multi-label topic classification."""
    nlp = pipeline or MedicalNLP()
    entity_tp = entity_fp = entity_fn = 0
    topic_counts: Counter[str] = Counter()
    evaluated = 0

    for example in examples:
        _validate_example(example, evaluated + 1)
        evaluated += 1
        text = example["text"]
        gold_entities = {
            (item["concept_id"], item["start"], item["end"])
            for item in example["entities"]
        }
        predicted_entities = {
            (item.concept_id, item.start, item.end)
            for item in nlp.extract_mentions(text)
        }
        entity_tp += len(gold_entities & predicted_entities)
        entity_fp += len(predicted_entities - gold_entities)
        entity_fn += len(gold_entities - predicted_entities)

        gold_topics = set(example["topics"])
        predicted_topics = {item.topic for item in nlp.classify_topics(text)}
        for topic in gold_topics | predicted_topics:
            if topic in gold_topics and topic in predicted_topics:
                topic_counts[f"{topic}:tp"] += 1
            elif topic in predicted_topics:
                topic_counts[f"{topic}:fp"] += 1
            else:
                topic_counts[f"{topic}:fn"] += 1

    if evaluated == 0:
        raise ValueError("The evaluation dataset is empty.")

    labels = sorted({key.rsplit(":", 1)[0] for key in topic_counts})
    per_topic = {
        label: _prf(
            topic_counts[f"{label}:tp"],
            topic_counts[f"{label}:fp"],
            topic_counts[f"{label}:fn"],
        )
        for label in labels
    }
    total_tp = sum(topic_counts[f"{label}:tp"] for label in labels)
    total_fp = sum(topic_counts[f"{label}:fp"] for label in labels)
    total_fn = sum(topic_counts[f"{label}:fn"] for label in labels)
    macro = {
        metric: sum(float(scores[metric]) for scores in per_topic.values()) / len(per_topic)
        if per_topic
        else 0.0
        for metric in ("precision", "recall", "f1")
    }
    return {
        "examples": evaluated,
        "entities": _prf(entity_tp, entity_fp, entity_fn),
        "topics": {
            "micro": _prf(total_tp, total_fp, total_fn),
            "macro": macro,
            "per_topic": per_topic,
        },
        "method": "exact entity span and concept ID; multi-label topic classification",
    }
