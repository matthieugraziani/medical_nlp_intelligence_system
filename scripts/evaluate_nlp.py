"""Run the baseline NLP evaluation against an annotated JSONL file."""

from __future__ import annotations

import argparse
import json

from src.nlp.evaluation import evaluate, load_jsonl


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        nargs="?",
        default="data/annotations/demo_gold.jsonl",
        help="Path to an annotated JSONL dataset.",
    )
    args = parser.parse_args()
    report = evaluate(load_jsonl(args.dataset))
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
