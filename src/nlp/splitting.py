"""Leakage-aware train/validation/test splitting grouped by source document."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from typing import Any

from src.nlp.corpus import validate_records


def split_records(
    records: list[dict[str, Any]],
    *,
    train_ratio: float = 0.8,
    validation_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 42,
    overwrite: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Assign splits by document, also keeping identical text in the same split."""
    ratios = (train_ratio, validation_ratio, test_ratio)
    if any(not 0 < ratio < 1 for ratio in ratios):
        raise ValueError("All split ratios must be between 0 and 1")
    if not math.isclose(sum(ratios), 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError("Train, validation and test ratios must sum to 1")
    if not records:
        raise ValueError("Cannot split an empty corpus")

    working = [dict(record) for record in records]
    if not overwrite and any("split" in record for record in working):
        raise ValueError("Corpus already contains split values; pass overwrite=True to replace them")
    for record in working:
        record.pop("split", None)

    validation = validate_records(working)
    if not validation["valid"]:
        raise ValueError(
            "Corpus validation failed: " + "; ".join(validation["errors"][:5])
        )

    parent = list(range(len(working)))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(left: int, right: int) -> None:
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left

    first_by_document: dict[str, int] = {}
    first_by_text: dict[str, int] = {}
    for index, record in enumerate(working):
        document_id = record.get("doc_id")
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError(f"Record {index + 1} needs a stable doc_id before splitting")
        if document_id in first_by_document:
            union(index, first_by_document[document_id])
        else:
            first_by_document[document_id] = index

        text = record["text"]
        if text in first_by_text:
            union(index, first_by_text[text])
        else:
            first_by_text[text] = index

    grouped: dict[int, list[int]] = defaultdict(list)
    for index in range(len(working)):
        grouped[find(index)].append(index)
    group_ids = list(grouped)
    if len(group_ids) < 3:
        raise ValueError("At least three independent document groups are required")

    random.Random(seed).shuffle(group_ids)
    group_count = len(group_ids)
    train_count = max(1, int(group_count * train_ratio))
    validation_count = max(1, int(group_count * validation_ratio))
    if train_count + validation_count >= group_count:
        train_count = group_count - 2
        validation_count = 1

    assignments: dict[int, str] = {}
    for group_id in group_ids[:train_count]:
        assignments[group_id] = "train"
    for group_id in group_ids[train_count : train_count + validation_count]:
        assignments[group_id] = "validation"
    for group_id in group_ids[train_count + validation_count :]:
        assignments[group_id] = "test"

    result = []
    for index, record in enumerate(working):
        record["split"] = assignments[find(index)]
        result.append(record)

    final_validation = validate_records(result)
    if not final_validation["valid"]:
        raise ValueError(
            "Generated splits failed leakage validation: "
            + "; ".join(final_validation["errors"][:5])
        )

    document_counts = {
        split: sum(value == split for value in assignments.values())
        for split in ("train", "validation", "test")
    }
    record_counts = {
        split: sum(record["split"] == split for record in result)
        for split in ("train", "validation", "test")
    }
    return result, {
        "seed": seed,
        "document_groups": len(group_ids),
        "document_group_counts": document_counts,
        "record_counts": record_counts,
        "valid": True,
    }
