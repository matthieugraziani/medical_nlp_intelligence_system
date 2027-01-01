"""Train and evaluate the experimental human-labeled relevance classifier."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from src.nlp.evaluation import load_jsonl
from src.nlp.relevance import (
    RelevanceNaiveBayes,
    evaluate_relevance_model,
    validate_relevance_splits,
)


def train_relevance_model(
    dataset: str | Path,
    output: str | Path,
) -> dict[str, Any]:
    """Fit on train only and evaluate on an explicit held-out test split."""
    examples = load_jsonl(dataset)
    validation_report = validate_relevance_splits(examples)
    if not validation_report["valid"]:
        raise ValueError(
            "Relevance corpus validation failed: "
            + "; ".join(validation_report["errors"][:5])
        )
    train_records = [item for item in examples if item.get("split") == "train"]
    validation_records = [item for item in examples if item.get("split") == "validation"]
    test_records = [item for item in examples if item.get("split") == "test"]
    if not train_records or not test_records:
        raise ValueError("The corpus must contain non-empty train and test splits")
    for item in train_records + validation_records + test_records:
        if item.get("annotation_method") != "human_review":
            raise ValueError("Only human-reviewed examples can train or evaluate the model")
        if item.get("label") not in {"relevant", "not_relevant"}:
            raise ValueError("Every example must have a valid relevance label")
        if not str(item.get("doc_id", "")).strip() or not str(item.get("text", "")).strip():
            raise ValueError("Every example needs a stable doc_id and non-empty text")

    model = RelevanceNaiveBayes().fit(train_records)
    metrics = evaluate_relevance_model(model, test_records)
    model.save(output)
    return {
        "model_path": str(output),
        "training_examples": len(train_records),
        "validation_examples": len(validation_records),
        "test_examples": len(test_records),
        "test_metrics": metrics,
        "model_type": "multinomial-naive-bayes-relevance",
        "limitations": model.to_dict()["limitations"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Split human-reviewed relevance JSONL.")
    parser.add_argument(
        "--output",
        default="models/medical-relevance-naive-bayes.json",
        help="Path for the trained JSON model.",
    )
    args = parser.parse_args()
    try:
        report = train_relevance_model(args.dataset, args.output)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
