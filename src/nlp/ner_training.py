
"""Optional spaCy NER training on reviewed, split medical annotation corpora."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any


def _entity_metrics(
    nlp: Any,
    examples: list[dict[str, Any]],
) -> dict[str, Any]:
    counts: dict[str, dict[str, int]] = {}
    for example in examples:
        gold = {
            (str(item["concept_id"]), int(item["start"]), int(item["end"]))
            for item in example["entities"]
        }
        doc = nlp(example["text"])
        predicted = {
            (entity.label_, entity.start_char, entity.end_char)
            for entity in doc.ents
        }
        labels = {item[0] for item in gold | predicted}
        for label in labels:
            label_counts = counts.setdefault(label, {"tp": 0, "fp": 0, "fn": 0})
            label_gold = {item for item in gold if item[0] == label}
            label_predicted = {item for item in predicted if item[0] == label}
            label_counts["tp"] += len(label_gold & label_predicted)
            label_counts["fp"] += len(label_predicted - label_gold)
            label_counts["fn"] += len(label_gold - label_predicted)

    per_label = {}
    for label, values in sorted(counts.items()):
        tp, fp, fn = values["tp"], values["fp"], values["fn"]
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        per_label[label] = {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

    tp = sum(item["tp"] for item in counts.values())
    fp = sum(item["fp"] for item in counts.values())
    fn = sum(item["fn"] for item in counts.values())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "examples": len(examples),
        "micro": {
            "true_positives": tp,
            "false_positives": fp,
            "false_negatives": fn,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        },
        "per_label": per_label,
        "method": "Exact concept ID and character-span match on held-out documents.",
    }


def train_ner_model(
    dataset: str | Path,
    output: str | Path,
    *,
    epochs: int = 20,
    dropout: float = 0.2,
    seed: int = 42,
) -> dict[str, Any]:
    """Train spaCy NER on train records and evaluate only on explicit test records."""
    if epochs < 1:
        raise ValueError("epochs must be at least 1")
    if not 0 <= dropout < 1:
        raise ValueError("dropout must be between 0 and 1")

    try:
        import spacy
        from spacy.training import Example
        from spacy.util import fix_random_seed, minibatch
    except ImportError as exc:
        raise RuntimeError(
            "spaCy is required for NER training. Install requirements-ml.txt."
        ) from exc

    from src.nlp.corpus import validate_records
    from src.nlp.evaluation import load_jsonl

    records = load_jsonl(dataset)
    validation = validate_records(records)
    if not validation["valid"]:
        raise ValueError(
            "Corpus validation failed: " + "; ".join(validation["errors"][:5])
        )

    train_records = [item for item in records if item.get("split") == "train"]
    test_records = [item for item in records if item.get("split") == "test"]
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

    labels = sorted(
        {
            str(entity["concept_id"])
            for record in train_records
            for entity in record["entities"]
        }
    )
    if not labels:
        raise ValueError("The training split contains no entity annotations.")

    fix_random_seed(seed)
    random.seed(seed)
    nlp = spacy.blank("xx")
    ner = nlp.add_pipe("ner")
    for label in labels:
        ner.add_label(label)

    training_examples = [
        Example.from_dict(
            nlp.make_doc(record["text"]),
            {
                "entities": [
                    (item["start"], item["end"], item["concept_id"])
                    for item in record["entities"]
                ]
            },
        )
        for record in train_records
    ]
    optimizer = nlp.initialize(lambda: training_examples)

    for _ in range(epochs):
        random.shuffle(training_examples)
        losses: dict[str, float] = {}
        for batch in minibatch(training_examples, size=8):
            nlp.update(batch, sgd=optimizer, drop=dropout, losses=losses)

    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    nlp.to_disk(destination)
    return {
        "model_path": str(destination),
        "model_type": "spaCy NER",
        "language_tokenizer": "xx",
        "epochs": epochs,
        "training_examples": len(train_records),
        "test_metrics": _entity_metrics(nlp, test_records),
        "labels": labels,
        "limitations": [
            "Experimental model trained only on the supplied annotated training split.",
            "Exact-span test metrics are not evidence of clinical validity.",
            "Performance depends on corpus size, annotation agreement, language and domain coverage.",
            "The model does not infer diagnosis or recommend patient management.",
        ],
    }
