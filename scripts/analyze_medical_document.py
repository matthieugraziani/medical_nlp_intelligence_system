"""Analyze a local medical text file with the deterministic NLP baseline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from src.nlp import MedicalNLP


def analyze_file(path: str | Path) -> dict[str, Any]:
    """Return structured NLP output for a UTF-8 text file without storing its content."""
    text = Path(path).read_text(encoding="utf-8")
    result = MedicalNLP().analyze(text)
    return {
        "source_file": Path(path).name,
        "character_count": len(text),
        "normalized_text": result.normalized_text,
        "mentions": [
            {
                "concept_id": item.concept_id,
                "label": item.label,
                "text": item.text,
                "start": item.start,
                "end": item.end,
            }
            for item in result.mentions
        ],
        "topics": [
            {
                "topic": item.topic,
                "matches": list(item.matches),
                "score": item.score,
            }
            for item in result.topics
        ],
        "limitations": [
            "Lexicon-based exploratory extraction; not a trained or clinically validated model.",
            "No diagnosis, treatment recommendation, or clinical decision support.",
            "Review extracted mentions and offsets before using them in a monitoring workflow.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="Path to a UTF-8 plain-text document.")
    parser.add_argument(
        "--output",
        help="Optional JSON output path. By default, the report is printed to stdout.",
    )
    args = parser.parse_args()

    try:
        report = analyze_file(args.input)
    except (OSError, UnicodeError) as exc:
        print(f"Cannot read input document: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
