"""SQLite persistence and change detection for incremental medical watch runs."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


class MedicalWatchStore:
    """Persist normalized source records and classify new, changed, and known items."""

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
                CREATE TABLE IF NOT EXISTS watched_records (
                    source TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    first_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (source, source_id)
                )
                """
            )
            # Rebaseline hashes written by older versions, which included
            # derived NLP fields. This prevents a one-time false "updated"
            # event for every existing record after deployment.
            rows = connection.execute(
                "SELECT source, source_id, payload FROM watched_records"
            ).fetchall()
            for row in rows:
                stored_record = json.loads(row["payload"])
                _, stable_digest = self._serialize(stored_record)
                connection.execute(
                    "UPDATE watched_records SET content_hash = ? "
                    "WHERE source = ? AND source_id = ?",
                    (stable_digest, row["source"], row["source_id"]),
                )

    # These fields are recomputed by the NLP/linking pipeline on every run.
    # They must not turn an unchanged source document into an "updated" event.
    _DERIVED_FIELDS = frozenset(
        {
            "mentions",
            "topics",
            "source_type",
            "priority_score",
            "priority_label",
            "priority_reasons",
            "regulatory_priority",
            "regulatory_priority_label",
            "source_priority",
            "query_match_ratio",
            "query_match_status",
            "query_matched_terms",
            "query_missing_terms",
            "related_records",
            "study_design",
            "study_design_label",
            "study_design_method",
            "study_design_reasons",
        }
    )

    @classmethod
    def _serialize(cls, record: dict[str, Any]) -> tuple[str, str]:
        """Persist the full record but hash only source-owned content.

        Derived NLP scores and cross-record links can change as the corpus or
        scoring implementation evolves; they are not source-document updates.
        """
        payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
        source_content = {
            key: value
            for key, value in record.items()
            if key not in cls._DERIVED_FIELDS
        }
        fingerprint = json.dumps(
            source_content,
            ensure_ascii=False,
            sort_keys=True,
        )
        digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()
        return payload, digest

    def ingest(self, records: list[dict[str, Any]]) -> dict[str, Any]:
        """Store records and return change events for this run."""
        events: list[dict[str, Any]] = []
        counts = {"new": 0, "updated": 0, "unchanged": 0}
        with self._connect() as connection:
            for record in records:
                source = str(record.get("source", "")).strip()
                source_id = str(record.get("source_id", "")).strip()
                if not source or not source_id:
                    raise ValueError("Every record must contain source and source_id")
                payload, digest = self._serialize(record)
                existing = connection.execute(
                    "SELECT content_hash FROM watched_records "
                    "WHERE source = ? AND source_id = ?",
                    (source, source_id),
                ).fetchone()
                if existing is None:
                    change = "new"
                    connection.execute(
                        "INSERT INTO watched_records "
                        "(source, source_id, payload, content_hash) VALUES (?, ?, ?, ?)",
                        (source, source_id, payload, digest),
                    )
                elif existing["content_hash"] != digest:
                    change = "updated"
                    connection.execute(
                        "UPDATE watched_records SET payload = ?, content_hash = ?, "
                        "last_seen = CURRENT_TIMESTAMP WHERE source = ? AND source_id = ?",
                        (payload, digest, source, source_id),
                    )
                else:
                    change = "unchanged"
                    connection.execute(
                        "UPDATE watched_records SET last_seen = CURRENT_TIMESTAMP "
                        "WHERE source = ? AND source_id = ?",
                        (source, source_id),
                    )
                counts[change] += 1
                if change != "unchanged":
                    events.append(
                        {
                            "change": change,
                            "source": source,
                            "source_id": source_id,
                            "title": record.get("title", ""),
                            "url": record.get("url", ""),
                        }
                    )
        return {"counts": counts, "events": events}

    def list_records(
        self,
        *,
        source: str | None = None,
        limit: int = 500,
    ) -> list[dict[str, Any]]:
        """Return the most recently observed records, optionally filtered by source."""
        if not 1 <= limit <= 5000:
            raise ValueError("limit must be between 1 and 5000")

        sql = "SELECT payload, first_seen, last_seen FROM watched_records "
        params: list[Any] = []
        if source:
            sql += "WHERE source = ? "
            params.append(source)
        sql += "ORDER BY last_seen DESC, source, source_id LIMIT ?"
        params.append(limit)

        with self._connect() as connection:
            rows = connection.execute(sql, params).fetchall()

        records = []
        for row in rows:
            record = json.loads(row["payload"])
            record["first_seen"] = row["first_seen"]
            record["last_seen"] = row["last_seen"]
            records.append(record)
        return records

    def count(self) -> int:
        """Return the number of unique records stored."""
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total FROM watched_records"
            ).fetchone()
        return int(row["total"])
