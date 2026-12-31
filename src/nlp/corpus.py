"""Corpus validation utilities for medical NLP annotation datasets."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.nlp.lexicon import MEDICAL_CONCEPTS, TOPIC_TERMS

ALLOWED_SPLITS = {"train", "validation", "test"}
ALLOWED_LANGUAGES = {"fr", "en", "other"}
ALLOWED_REVIEW_STATUSES = {"unreviewed", "double_annotated", "adjudicated"}


def validate_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate annotations and detect duplicate text or document split leakage."""
    errors: list[str] = []
    warnings: list[str] = []
    valid_records: list[dict[str, Any]] = []
    known_concepts = set(MEDICAL_CONCEPTS)
    known_topics = set(TOPIC_TERMS)
    document_splits: dict[str, set[str]] = defaultdict(set)
    text_splits: dict[str, set[str]] = defaultdict(set)
    seen_text: set[str] = set()

    for index, record in enumerate(records, start=1):
        prefix = f"Record {index}"
        if not isinstance(record, dict):
            errors.append(f"{prefix}: record must be a JSON object.")
            continue

        text = record.get("text")
        entities = record.get("entities")
        topics = record.get("topics")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{prefix}: text must be a non-empty string.")
            continue
        if not isinstance(entities, list):
            errors.append(f"{prefix}: entities must be a list.")
            continue
        if not isinstance(topics, list):
            errors.append(f"{prefix}: topics must be a list.")
            continue

        record_valid = True
        entity_keys: set[tuple[str, int, int]] = set()
        for entity_index, entity in enumerate(entities, start=1):
            entity_prefix = f"{prefix}, entity {entity_index}"
            if not isinstance(entity, dict):
                errors.append(f"{entity_prefix}: annotation must be an object.")
                record_valid = False
                continue
            concept_id = entity.get("concept_id")
            start = entity.get("start")
            end = entity.get("end")
            if not isinstance(concept_id, str) or concept_id not in known_concepts:
                errors.append(f"{entity_prefix}: unknown concept_id {concept_id!r}.")
                record_valid = False
            if type(start) is not int or type(end) is not int:
                errors.append(f"{entity_prefix}: start and end must be integers.")
                record_valid = False
                continue
            if not 0 <= start < end <= len(text):
                errors.append(f"{entity_prefix}: offsets are outside the text.")
                record_valid = False
                continue
            key = (str(concept_id), start, end)
            if key in entity_keys:
                errors.append(f"{entity_prefix}: duplicate entity annotation {key!r}.")
                record_valid = False
            entity_keys.add(key)

        topics_are_strings = all(isinstance(item, str) for item in topics)
        if not topics_are_strings:
            errors.append(f"{prefix}: topics must contain only strings.")
            record_valid = False
        elif len(topics) != len(set(topics)):
            errors.append(f"{prefix}: topics must be unique.")
            record_valid = False
        for topic in topics:
            if not isinstance(topic, str) or topic not in known_topics:
                errors.append(f"{prefix}: unknown or invalid topic {topic!r}.")
                record_valid = False

        language = record.get("language")
        if language is not None and (
            not isinstance(language, str) or language not in ALLOWED_LANGUAGES
        ):
            errors.append(f"{prefix}: unsupported language {language!r}.")
            record_valid = False

        review_status = record.get("review_status")
        if review_status is not None and (
            not isinstance(review_status, str)
            or review_status not in ALLOWED_REVIEW_STATUSES
        ):
            errors.append(f"{prefix}: unsupported review_status {review_status!r}.")
            record_valid = False

        split = record.get("split")
        doc_id = record.get("doc_id")
        if split is not None:
            if not isinstance(split, str) or split not in ALLOWED_SPLITS:
                errors.append(f"{prefix}: unsupported split {split!r}.")
                record_valid = False
            elif not isinstance(doc_id, str) or not doc_id.strip():
                errors.append(f"{prefix}: doc_id is required when split is assigned.")
                record_valid = False
            else:
                document_splits[doc_id].add(split)
                text_splits[text].add(split)

        if text in seen_text:
            warnings.append(f"{prefix}: duplicate text detected.")
        seen_text.add(text)
        if record_valid:
            valid_records.append(record)

    for doc_id, splits in sorted(document_splits.items()):
        if len(splits) > 1:
            errors.append(
                f"Document {doc_id!r} appears in multiple splits: {', '.join(sorted(splits))}."
            )

    for duplicate_text, splits in text_splits.items():
        if len(splits) > 1:
            errors.append(
                "Identical text appears across dataset splits "
                f"({', '.join(sorted(splits))}); possible data leakage."
            )

    return {
        "records": len(records),
        "valid_records": len(valid_records),
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "valid": not errors,
    }


def validate_jsonl(path: str | Path) -> dict[str, Any]:
    """Load a JSONL corpus and return a validation report."""
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                errors.append(f"Line {line_number}: invalid JSON: {exc.msg}.")
                continue
            if not isinstance(value, dict):
                errors.append(f"Line {line_number}: each JSONL row must be an object.")
                continue
            records.append(value)

    report = validate_records(records)
    if errors:
        report["errors"] = errors + report["errors"]
        report["error_count"] = len(report["errors"])
        report["valid"] = False
    return report
