"""Tests for relevance-model inference CLI."""

import json
import sys

from scripts.predict_watch_relevance import main
from src.nlp.relevance import RelevanceNaiveBayes
from src.sources.watch_store import MedicalWatchStore


def test_predict_cli_exports_model_scores(monkeypatch, tmp_path) -> None:
    database = tmp_path / "watch.sqlite3"
    store = MedicalWatchStore(database)
    store.ingest([
        {
            "source": "PubMed",
            "source_id": "123",
            "title": "Glioblastoma MRI",
            "text": "Brain tumor imaging research.",
            "url": "https://pubmed.ncbi.nlm.nih.gov/123/",
        }
    ])
    model = RelevanceNaiveBayes().fit([
        {
            "text": "glioblastoma brain tumor MRI",
            "label": "relevant",
            "annotation_method": "human_review",
        },
        {
            "text": "glioma radiology imaging",
            "label": "relevant",
            "annotation_method": "human_review",
        },
        {
            "text": "cooking recipe kitchen",
            "label": "not_relevant",
            "annotation_method": "human_review",
        },
        {
            "text": "football sports match",
            "label": "not_relevant",
            "annotation_method": "human_review",
        },
    ])
    model_path = tmp_path / "model.json"
    model.save(model_path)
    output = tmp_path / "predictions.jsonl"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "predict_watch_relevance",
            "--database",
            str(database),
            "--model",
            str(model_path),
            "--output",
            str(output),
        ],
    )

    assert main() == 0
    row = json.loads(output.read_text(encoding="utf-8").splitlines()[0])
    assert row["source_id"] == "123"
    assert row["prediction"] == "relevant"
    assert "relative_scores" in row
