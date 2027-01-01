"""Train and evaluate an experimental medical topic classifier."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from src.nlp.corpus import validate_records
from src.nlp.evaluation import load_jsonl
from src.nlp.topic_model import TopicNaiveBayes


def evaluate_topic_model(
    model: TopicNaiveBayes,
    examples: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate multi-label predictions on a held-out test split."""
    counts = {
        topic: {"tp": 0, "fp": 0, "fn": 0}
        for topic in model.topics
    }
    for example in examples:
        expected = set(example["topics"])
        predicted = set(model.predict_topics(example["text"]))
        for topic in model.topics:
            if topic in expected and topic in predicted:
                counts[topic]["tp"] += 1
            elif topic in predicted:
                counts[topic]["fp"] += 1
            elif topic in expected:
                counts[topic]["fn"] += 1

    per_topic = {}
    for topic, values in counts.items():
        tp, fp, fn = values["tp"], values["fp"], values["fn"]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        per_topic[topic] = {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    totals = {
        key: sum(values[key] for values in counts.values())
        for key in ("tp", "fp", "fn")
    }
    tp, fp, fn = totals["tp"], totals["fp"], totals["fn"]
    micro_precision = tp / (tp + fp) if tp + fp else 0.0
    micro_recall = tp / (tp + fn) if tp + fn else 0.0
    micro_f1 = (
        2 * micro_precision * micro_recall / (micro_precision + micro_recall)
        if micro_precision + micro_recall else 0.0
    )
    return {
        "examples": len(examples),
        "micro": {
            "precision": micro_precision,
            "recall": micro_recall,
            "f1": micro_f1,
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
        },
        "macro_f1": (
            sum(item["f1"] for item in per_topic.values()) / len(per_topic)
            if per_topic else 0.0
        ),
        "per_topic": per_topic,
        "interpretation": (
            "Experimental topic-classification metrics on the held-out split; "
            "not evidence of clinical validity."
        ),
    }


def train_topic_model(
    dataset: str | Path,
    output: str | Path,
) -> dict[str, Any]:
    """Train only on train records and report metrics on explicit test records."""
    examples = load_jsonl(dataset)
    validation = validate_records(examples)
    if not validation["valid"]:
        raise ValueError(
            "Corpus validation failed: " + "; ".join(validation["errors"][:5])
        )

    train_records = [item for item in examples if item.get("split") == "train"]
    test_records = [item for item in examples if item.get("split") == "test"]
    if not train_records or not test_records:
        raise ValueError(
            "The corpus must contain explicit non-empty train and test splits."
        )
    unreviewed = [
        item for item in train_records + test_records
        if item.get("review_status") != "adjudicated"
    ]
    if unreviewed:
        raise ValueError(
            f"{len(unreviewed)} train/test record(s) are not adjudicated; "
            "set review_status='adjudicated' only after manual review."
        )

    model = TopicNaiveBayes().fit(train_records)
    metrics = evaluate_topic_model(model, test_records)
    model.save(output)
    return {
        "model_path": str(output),
        "training_examples": len(train_records),
        "test_metrics": metrics,
        "model_type": "one-vs-rest-multinomial-naive-bayes",
        "limitations": model.to_dict()["limitations"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Annotated JSONL with explicit train/test splits.")
    parser.add_argument(
        "--output",
        default="models/medical-topic-naive-bayes.json",
        help="Path for the trained JSON model.",
    )
    args = parser.parse_args()
    try:
        report = train_topic_model(args.dataset, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
