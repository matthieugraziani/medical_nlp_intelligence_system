"""Tests for human feedback storage and local relevance-corpus export."""

import json

import pytest

from src.nlp.feedback import WatchFeedbackStore, export_reviewed_feedback


def test_feedback_is_saved_and_updated(tmp_path) -> None:
    store = WatchFeedbackStore(tmp_path / "watch.sqlite3")
    first = store.save_feedback(
        "PubMed", "123", "relevant", topic_labels=["oncology", "MRI"],
        reviewer_note="Public abstract is relevant.",
    )
    assert first["relevance"] == "relevant"
    assert first["topic_labels"] == ["MRI", "oncology"]

    updated = store.save_feedback(
        "PubMed", "123", "not_relevant", topic_labels=["other"]
    )
    assert updated["relevance"] == "not_relevant"
    assert updated["topic_labels"] == ["other"]
    assert store.list_feedback()[0]["source_id"] == "123"


@pytest.mark.parametrize(
    ("source", "source_id", "relevance"),
    [
        ("", "123", "relevant"),
        ("PubMed", "", "relevant"),
        ("PubMed", "123", "unknown"),
    ],
)
def test_feedback_rejects_invalid_identifiers_and_labels(
    tmp_path, source, source_id, relevance
) -> None:
    store = WatchFeedbackStore(tmp_path / "watch.sqlite3")
    with pytest.raises(ValueError):
        store.save_feedback(source, source_id, relevance)


def test_feedback_validates_note_and_topic_limits(tmp_path) -> None:
    store = WatchFeedbackStore(tmp_path / "watch.sqlite3")
    with pytest.raises(ValueError, match="2000"):
        store.save_feedback("PubMed", "123", "relevant", reviewer_note="x" * 2001)
    with pytest.raises(ValueError, match="topic_labels"):
        store.save_feedback(
            "PubMed", "123", "relevant", topic_labels=[f"topic-{n}" for n in range(21)]
        )


def test_export_contains_only_reviewed_records_and_preserves_provenance(tmp_path) -> None:
    store = WatchFeedbackStore(tmp_path / "watch.sqlite3")
    store.save_feedback("PubMed", "123", "relevant", topic_labels=["oncology"])
    store.save_feedback("ClinicalTrials.gov", "NCT1", "needs_review")
    store.save_feedback("PubMed", "456", "not_relevant")
    records = [
        {
            "source": "PubMed", "source_id": "123", "title": "Synthetic paper",
            "text": "Public abstract.", "url": "https://pubmed.ncbi.nlm.nih.gov/123/",
        },
        {
            "source": "PubMed", "source_id": "456", "title": "Other paper",
            "text": "Other abstract.", "url": "https://pubmed.ncbi.nlm.nih.gov/456/",
        },
    ]
    output = tmp_path / "outputs" / "feedback.jsonl"
    count = export_reviewed_feedback(records, store.list_feedback(), output)
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]

    assert count == 2
    assert {row["label"] for row in rows} == {"relevant", "not_relevant"}
    assert rows[0]["schema_version"] == "medical-watch-relevance-v1"
    assert all(row["annotation_method"] == "human_review" for row in rows)
    assert all(row["source_url"].startswith("https://") for row in rows)
    assert all("reviewer_note" not in row for row in rows)
