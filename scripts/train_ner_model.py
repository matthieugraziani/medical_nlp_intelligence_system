"""Train an experimental spaCy medical NER model from a split JSONL corpus."""

from __future__ import annotations

import argparse
import json
import sys

from src.nlp.ner_training import train_ner_model


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Annotated JSONL with explicit train/test splits.")
    parser.add_argument("--output", default="models/medical-ner", help="Output spaCy model directory.")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        report = train_ner_model(
            args.dataset,
            args.output,
            epochs=args.epochs,
            dropout=args.dropout,
            seed=args.seed,
        )
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"NER training failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
