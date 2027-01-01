"""Create leakage-aware train/validation/test splits for an annotated JSONL corpus."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.nlp.evaluation import load_jsonl
from src.nlp.splitting import split_records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", help="Annotated JSONL with a stable doc_id per source document.")
    parser.add_argument("--output", required=True, help="Destination JSONL with split assignments.")
    parser.add_argument("--train-ratio", type=float, default=0.8)
    parser.add_argument("--validation-ratio", type=float, default=0.1)
    parser.add_argument("--test-ratio", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--overwrite-splits", action="store_true")
    args = parser.parse_args()

    try:
        records, report = split_records(
            load_jsonl(args.dataset),
            train_ratio=args.train_ratio,
            validation_ratio=args.validation_ratio,
            test_ratio=args.test_ratio,
            seed=args.seed,
            overwrite=args.overwrite_splits,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )
    report["output"] = str(destination)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
