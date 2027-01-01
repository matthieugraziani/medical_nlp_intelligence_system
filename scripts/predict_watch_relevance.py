"""Apply a trained relevance model to the current medical-watch database."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from src.nlp.relevance import RelevanceNaiveBayes, predict_relevance_records
from src.sources.watch_store import MedicalWatchStore


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="data/medical_watch.sqlite3")
    parser.add_argument(
        "--model",
        default="models/medical-relevance-naive-bayes.json",
        help="Path to a model trained from human-reviewed feedback.",
    )
    parser.add_argument(
        "--output",
        default="outputs/watch-relevance-predictions.jsonl",
    )
    args = parser.parse_args()
    try:
        model = RelevanceNaiveBayes.load(args.model)
        records = MedicalWatchStore(args.database).list_records(limit=5000)
        predictions = predict_relevance_records(model, records)
    except (OSError, ValueError, KeyError) as exc:
        parser.error(str(exc))

    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8") as handle:
        for record in predictions:
            item = {
                "source": record.get("source", ""),
                "source_id": record.get("source_id", ""),
                "title": record.get("title", ""),
                "url": record.get("url", ""),
                "prediction": record["ml_relevance_prediction"],
                "relative_scores": record["ml_relevance_scores"],
                "model_type": "multinomial-naive-bayes-relevance",
                "interpretation": "Experimental ranking score, not a calibrated probability.",
            }
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(
        json.dumps(
            {"predicted_records": len(predictions), "output": str(destination)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
