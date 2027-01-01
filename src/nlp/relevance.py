"""Human-labeled relevance classifier and leakage-aware corpus splitting.

This lightweight multinomial Naive Bayes baseline is experimental. Its scores
are ranking values, not calibrated probabilities or clinical recommendations.
"""

from __future__ import annotations

import json
import math
import random
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

RELEVANCE_LABELS = ("not_relevant", "relevant")
_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return _TOKEN_PATTERN.findall(plain)


def load_relevance_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Load relevance JSONL without imposing the separate NER corpus schema."""
    records: list[dict[str, Any]] = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Line {line_number}: invalid relevance JSON: {exc.msg}"
                ) from exc
            if not isinstance(value, dict):
                raise ValueError(f"Line {line_number}: relevance record must be an object")
            records.append(value)
    return records


def split_relevance_records(
    records: list[dict[str, Any]],
    *,
    train_ratio: float = 0.8,
    validation_ratio: float = 0.1,
    test_ratio: float = 0.1,
    seed: int = 42,
    overwrite: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Split by source document and exact text to prevent direct leakage."""
    ratios = (train_ratio, validation_ratio, test_ratio)
    if any(not 0 < ratio < 1 for ratio in ratios):
        raise ValueError("All split ratios must be between 0 and 1")
    if not math.isclose(sum(ratios), 1.0, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError("Train, validation and test ratios must sum to 1")
    if not records:
        raise ValueError("Cannot split an empty relevance corpus")

    working = [dict(record) for record in records]
    if not overwrite and any("split" in record for record in working):
        raise ValueError("Corpus already contains split values; pass overwrite=True")
    for record in working:
        record.pop("split", None)
        if not isinstance(record.get("doc_id"), str) or not record["doc_id"].strip():
            raise ValueError("Every relevance example needs a stable doc_id")
        if not isinstance(record.get("text"), str) or not record["text"].strip():
            raise ValueError("Every relevance example needs non-empty text")
        if record.get("label") not in RELEVANCE_LABELS:
            raise ValueError("Every relevance example needs a valid human relevance label")
        if record.get("annotation_method") != "human_review":
            raise ValueError("Only annotation_method=human_review examples can be split")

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
        document_id = record["doc_id"]
        text = record["text"]
        if document_id in first_by_document:
            union(index, first_by_document[document_id])
        else:
            first_by_document[document_id] = index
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

    result = [
        {**record, "split": assignments[find(index)]}
        for index, record in enumerate(working)
    ]
    record_counts = {
        split: sum(record["split"] == split for record in result)
        for split in ("train", "validation", "test")
    }
    group_counts = {
        split: sum(value == split for value in assignments.values())
        for split in ("train", "validation", "test")
    }
    label_counts = {
        split: dict(sorted(Counter(
            record["label"] for record in result if record["split"] == split
        ).items()))
        for split in ("train", "validation", "test")
    }
    return result, {
        "seed": seed,
        "document_groups": len(group_ids),
        "document_group_counts": group_counts,
        "record_counts": record_counts,
        "label_counts": label_counts,
        "valid": True,
    }


def validate_relevance_splits(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Validate labels, split names and document/text separation."""
    errors: list[str] = []
    document_splits: dict[str, set[str]] = defaultdict(set)
    text_splits: dict[str, set[str]] = defaultdict(set)
    for index, record in enumerate(records, start=1):
        split = record.get("split")
        doc_id = record.get("doc_id")
        text = record.get("text")
        if split not in {"train", "validation", "test"}:
            errors.append(f"Record {index}: missing or invalid split.")
            continue
        if not isinstance(doc_id, str) or not doc_id.strip():
            errors.append(f"Record {index}: stable doc_id is required.")
        if not isinstance(text, str) or not text.strip():
            errors.append(f"Record {index}: non-empty text is required.")
        if record.get("label") not in RELEVANCE_LABELS:
            errors.append(f"Record {index}: invalid relevance label.")
        if record.get("annotation_method") != "human_review":
            errors.append(f"Record {index}: only human-reviewed labels are accepted.")
        if isinstance(doc_id, str) and doc_id.strip():
            document_splits[doc_id].add(str(split))
        if isinstance(text, str) and text.strip():
            text_splits[text].add(str(split))

    for doc_id, splits in sorted(document_splits.items()):
        if len(splits) > 1:
            errors.append(
                f"Document {doc_id!r} appears in multiple splits: {', '.join(sorted(splits))}."
            )
    for text, splits in text_splits.items():
        if len(splits) > 1:
            errors.append(
                "Identical text appears across relevance splits "
                f"({', '.join(sorted(splits))})."
            )
    return {
        "records": len(records),
        "error_count": len(errors),
        "errors": errors,
        "valid": not errors,
    }


class RelevanceNaiveBayes:
    """Binary multinomial Naive Bayes baseline trained on human labels."""

    def __init__(self, *, alpha: float = 1.0, threshold: float = 0.5) -> None:
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        if not 0 < threshold < 1:
            raise ValueError("threshold must be between 0 and 1")
        self.alpha = float(alpha)
        self.threshold = float(threshold)
        self.vocabulary: set[str] = set()
        self.document_counts = {label: 0 for label in RELEVANCE_LABELS}
        self.token_counts = {label: Counter() for label in RELEVANCE_LABELS}
        self.token_totals = {label: 0 for label in RELEVANCE_LABELS}
        self.total_documents = 0

    def fit(self, examples: list[dict[str, Any]]) -> RelevanceNaiveBayes:
        """Fit from examples with text and a human-reviewed binary label."""
        if not examples:
            raise ValueError("Training examples cannot be empty")
        self.vocabulary = set()
        self.document_counts = {label: 0 for label in RELEVANCE_LABELS}
        self.token_counts = {label: Counter() for label in RELEVANCE_LABELS}
        self.token_totals = {label: 0 for label in RELEVANCE_LABELS}

        for example in examples:
            text = example.get("text")
            label = example.get("label")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("Each example needs non-empty text")
            if label not in RELEVANCE_LABELS:
                raise ValueError("Each example needs a valid relevance label")
            if example.get("annotation_method") != "human_review":
                raise ValueError("Only human-reviewed examples can train this model")
            tokens = Counter(_tokenize(text))
            self.document_counts[label] += 1
            self.token_counts[label].update(tokens)
            self.token_totals[label] += sum(tokens.values())
            self.vocabulary.update(tokens)

        if any(self.document_counts[label] == 0 for label in RELEVANCE_LABELS):
            raise ValueError("Training data must contain both relevance classes")
        self.total_documents = len(examples)
        return self

    def predict_scores(self, text: str) -> dict[str, float]:
        """Return relative class scores; they are not calibrated probabilities."""
        if self.total_documents == 0:
            raise RuntimeError("The relevance model has not been fitted")
        tokens = Counter(_tokenize(text))
        vocabulary_size = max(1, len(self.vocabulary))
        log_scores: dict[str, float] = {}
        for label in RELEVANCE_LABELS:
            log_score = math.log(self.document_counts[label] / self.total_documents)
            denominator = self.token_totals[label] + self.alpha * vocabulary_size
            for token, count in tokens.items():
                if token not in self.vocabulary:
                    continue
                probability = (
                    self.token_counts[label][token] + self.alpha
                ) / denominator
                log_score += count * math.log(probability)
            log_scores[label] = log_score

        maximum = max(log_scores.values())
        exponentials = {
            label: math.exp(value - maximum)
            for label, value in log_scores.items()
        }
        total = sum(exponentials.values())
        return {label: value / total for label, value in exponentials.items()}

    def predict(self, text: str, *, threshold: float | None = None) -> str:
        """Return relevant/not_relevant using a fixed, explicit threshold."""
        selected_threshold = self.threshold if threshold is None else threshold
        if not 0 < selected_threshold < 1:
            raise ValueError("threshold must be between 0 and 1")
        scores = self.predict_scores(text)
        return (
            "relevant"
            if scores["relevant"] >= selected_threshold
            else "not_relevant"
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize the fitted model to JSON-compatible data."""
        if self.total_documents == 0:
            raise RuntimeError("The relevance model has not been fitted")
        return {
            "format_version": 1,
            "model_type": "multinomial-naive-bayes-relevance",
            "alpha": self.alpha,
            "threshold": self.threshold,
            "total_documents": self.total_documents,
            "vocabulary": sorted(self.vocabulary),
            "classes": {
                label: {
                    "document_count": self.document_counts[label],
                    "token_total": self.token_totals[label],
                    "token_counts": dict(self.token_counts[label]),
                }
                for label in RELEVANCE_LABELS
            },
            "limitations": [
                "Experimental baseline trained on human-reviewed relevance labels only.",
                "Scores are not calibrated probabilities.",
                "Performance depends on the size, balance and quality of the reviewed corpus.",
                "Not validated for clinical, regulatory or treatment decisions.",
            ],
        }

    def save(self, path: str | Path) -> None:
        """Save the fitted model as JSON."""
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> RelevanceNaiveBayes:
        """Load a previously saved relevance model."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format_version") != 1 or data.get("model_type") != "multinomial-naive-bayes-relevance":
            raise ValueError("Unsupported relevance model format")
        model = cls(alpha=float(data["alpha"]), threshold=float(data["threshold"]))
        model.total_documents = int(data["total_documents"])
        model.vocabulary = set(data["vocabulary"])
        for label in RELEVANCE_LABELS:
            values = data["classes"][label]
            model.document_counts[label] = int(values["document_count"])
            model.token_totals[label] = int(values["token_total"])
            model.token_counts[label] = Counter(values["token_counts"])
        return model


def evaluate_relevance_model(
    model: RelevanceNaiveBayes,
    examples: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate the model on a held-out test split."""
    confusion = {
        actual: {predicted: 0 for predicted in RELEVANCE_LABELS}
        for actual in RELEVANCE_LABELS
    }
    for example in examples:
        actual = str(example["label"])
        predicted = model.predict(str(example["text"]))
        confusion[actual][predicted] += 1

    per_class: dict[str, dict[str, float | int]] = {}
    f1_values = []
    total_correct = 0
    for label in RELEVANCE_LABELS:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in RELEVANCE_LABELS if other != label)
        fn = sum(confusion[label][other] for other in RELEVANCE_LABELS if other != label)
        support = sum(confusion[label].values())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        per_class[label] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "support": support,
        }
        f1_values.append(f1)
        total_correct += tp

    total = sum(sum(values.values()) for values in confusion.values())
    return {
        "examples": total,
        "accuracy": total_correct / total if total else 0.0,
        "macro_f1": sum(f1_values) / len(f1_values),
        "per_class": per_class,
        "confusion_matrix": confusion,
        "interpretation": (
            "Experimental relevance-classification metrics on the held-out test split; "
            "not evidence of clinical validity."
        ),
    }



def predict_relevance_records(
    model: RelevanceNaiveBayes,
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return copies of records enriched with experimental relevance predictions."""
    enriched = []
    for record in records:
        text = " ".join(
            (str(record.get("title", "")), str(record.get("text", "")))
        ).strip()
        scores = model.predict_scores(text)
        enriched.append(
            {
                **record,
                "ml_relevance_prediction": model.predict(text),
                "ml_relevance_scores": scores,
                "ml_relevance_score": scores["relevant"],
            }
        )
    return enriched
