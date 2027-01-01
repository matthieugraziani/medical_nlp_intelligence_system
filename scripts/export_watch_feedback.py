"""Export human-reviewed medical-watch relevance labels as JSONL."""

from __future__ import annotations

import argparse
import json

from src.nlp.feedback import WatchFeedbackStore, export_reviewed_feedback
from src.sources.watch_store import MedicalWatchStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="data/medical_watch.sqlite3")
    parser.add_argument("--output", default="outputs/watch-feedback.jsonl")
    args = parser.parse_args()

    records = MedicalWatchStore(args.database).list_records(limit=5000)
    feedback = WatchFeedbackStore(args.database).list_feedback(limit=5000)
    count = export_reviewed_feedback(records, feedback, args.output)
    print(
        json.dumps(
            {"exported_examples": count, "output": args.output},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
