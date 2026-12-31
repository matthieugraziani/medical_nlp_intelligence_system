"""Validate a JSONL medical NLP annotation corpus."""

from __future__ import annotations

import argparse
import json
import sys

from src.nlp.corpus import validate_jsonl


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "corpus",
        nargs="?",
        default="data/annotations/demo_gold.jsonl",
        help="Path to the JSONL corpus (default: demo_gold.jsonl).",
    )
    args = parser.parse_args()
    report = validate_jsonl(args.corpus)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
