"""Import a local FRASIMED ZIP into a provenance-preserving JSONL corpus."""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
from typing import Any

from src.nlp.frasimed import import_frasimed_archive, load_mapping


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="Path to the locally downloaded FRASIMED.zip.")
    parser.add_argument(
        "--mapping",
        default="data/annotations/frasimed_mapping.json",
        help="Reviewed exact source-label mapping JSON.",
    )
    parser.add_argument(
        "--output",
        default="outputs/frasimed-import.jsonl",
        help="Destination JSONL (ignored by Git by default).",
    )
    parser.add_argument("--max-documents", type=int)
    args = parser.parse_args()

    try:
        mapping = load_mapping(args.mapping)
        report = import_frasimed_archive(
            args.archive,
            mapping,
            max_documents=args.max_documents,
        )
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        print(f"FRASIMED import failed: {exc}", file=sys.stderr)
        return 2

    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as stream:
        for record in report.pop("records"):
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")

    report["output"] = str(destination)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
