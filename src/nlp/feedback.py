"""Human review storage and export for medical-watch relevance feedback.

Only source identifiers, labels and optional reviewer notes are stored in the
feedback table. Public titles and abstracts are joined only during local export.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable

_ALLOWED_RELEVANCE = {"relevant", "not_relevant", "needs_review"}


class WatchFeedbackStore:
    """Persist human relevance decisions alongside the watch database."""

    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS watch_feedback (
                    source TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    relevance TEXT NOT NULL,
                    topic_labels TEXT NOT NULL DEFAULT '[]',
                    reviewer_note TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (source, source_id)
                )
                """
            )

    def save_feedback(
        self,
        source: str,
        source_id: str,
        relevance: str,
        *,
        topic_labels: Iterable[str] = (),
        reviewer_note: str = "",
    ) -> dict[str, Any]:
        """Insert or update a human relevance label for one source record."""
        source = source.strip()
        source_id = source_id.strip()
        relevance = relevance.strip()
        if not source or not source_id:
            raise ValueError("source and source_id are required")
        if relevance not in _ALLOWED_RELEVANCE:
            raise ValueError(
                "relevance must be relevant, not_relevant or needs_review"
            )

        labels = sorted(
            {
                str(label).strip()
                for label in topic_labels
                if str(label).strip()
            }
        )
        if len(labels) > 20 or any(len(label) > 100 for label in labels):
            raise ValueError("topic_labels must contain at most 20 labels of 100 characters")
        note = str(reviewer_note).strip()
        if len(note) > 2000:
            raise ValueError("reviewer_note must not exceed 2000 characters")

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO watch_feedback
                    (source, source_id, relevance, topic_labels, reviewer_note, updated_at)
                VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(source, source_id) DO UPDATE SET
                    relevance = excluded.relevance,
                    topic_labels = excluded.topic_labels,
                    reviewer_note = excluded.reviewer_note,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (source, source_id, relevance, json.dumps(labels, ensure_ascii=False), note),
            )
        return self.get_feedback(source, source_id) or {}

    def get_feedback(self, source: str, source_id: str) -> dict[str, Any] | None:
        """Return the saved feedback for a source record, if any."""
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT source, source_id, relevance, topic_labels, reviewer_note, updated_at
                FROM watch_feedback WHERE source = ? AND source_id = ?
                """,
                (source, source_id),
            ).fetchone()
        if row is None:
            return None
        result = dict(row)
        result["topic_labels"] = json.loads(result["topic_labels"])
        return result

    def list_feedback(self, *, limit: int = 5000) -> list[dict[str, Any]]:
        """List saved feedback, newest first."""
        if not 1 <= limit <= 5000:
            raise ValueError("limit must be between 1 and 5000")
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT source, source_id, relevance, topic_labels, reviewer_note, updated_at
                FROM watch_feedback ORDER BY updated_at DESC, source, source_id LIMIT ?
                """,
                (limit,),
            ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["topic_labels"] = json.loads(item["topic_labels"])
            results.append(item)
        return results


def export_reviewed_feedback(
    records: list[dict[str, Any]],
    feedback: list[dict[str, Any]],
    output: str | Path,
) -> int:
    """Export reviewed relevance examples as local JSONL with source provenance."""
    by_key = {
        (str(record.get("source", "")), str(record.get("source_id", ""))): record
        for record in records
    }
    destination = Path(output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with destination.open("w", encoding="utf-8") as handle:
        for item in feedback:
            relevance = str(item.get("relevance", ""))
            if relevance not in {"relevant", "not_relevant"}:
                continue
            key = (str(item.get("source", "")), str(item.get("source_id", "")))
            record = by_key.get(key)
            if record is None:
                continue
            example = {
                "schema_version": "medical-watch-relevance-v1",
                "doc_id": f"{key[0]}:{key[1]}",
                "source": key[0],
                "source_id": key[1],
                "source_url": str(record.get("url", "")),
                "title": str(record.get("title", "")),
                "text": str(record.get("text", "")),
                "label": relevance,
                "topic_labels": list(item.get("topic_labels") or []),
                "annotation_method": "human_review",
            }
            handle.write(json.dumps(example, ensure_ascii=False) + "\n")
            count += 1
    return count
