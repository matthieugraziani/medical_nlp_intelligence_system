"""Run the unified medical watch and report only new or changed records."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

from scripts.full_medical_watch import build_full_medical_feed
from src.sources.watch_store import MedicalWatchStore
from src.notifications.watch_alerts import send_watch_notifications


def _parse_publication_date(value: str) -> datetime | None:
    """Parse ISO or RFC 2822 dates as timezone-aware UTC timestamps."""
    if not value:
        return None
    candidate = value.strip()
    try:
        parsed = datetime.fromisoformat(candidate.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(candidate)
        except (TypeError, ValueError, OverflowError):
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _publication_recency(
    record: dict[str, Any],
    *,
    now: datetime | None = None,
    recent_days: int = 7,
) -> str:
    """Distinguish a recent publication from a record merely discovered today."""
    metadata = record.get("metadata") or {}
    date_semantics = str(metadata.get("date_semantics", "publication_date"))
    if record.get("source") == "ClinicalTrials.gov" or date_semantics == "study_start_date":
        return "not_a_publication_date"
    published_at = _parse_publication_date(str(record.get("date", "")))
    if published_at is None:
        return "publication_date_unknown"
    reference = now or datetime.now(timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=timezone.utc)
    cutoff = reference.astimezone(timezone.utc) - timedelta(days=recent_days)
    if cutoff <= published_at <= reference.astimezone(timezone.utc):
        return "published_within_7_days"
    if published_at > reference.astimezone(timezone.utc):
        return "future_or_invalid_publication_date"
    return "published_earlier"


def build_incremental_report(
    query: str,
    *,
    database: str | Path,
    retmax: int = 20,
    page_size: int = 20,
    max_trials: int | None = None,
    rss_limit: int = 20,
    email: str | None = None,
) -> dict[str, Any]:
    """Collect a feed, persist it, and return detected changes."""
    feed = build_full_medical_feed(
        query,
        retmax=retmax,
        page_size=page_size,
        max_trials=max_trials,
        rss_limit=rss_limit,
        email=email,
    )
    store = MedicalWatchStore(database)
    changes = store.ingest(feed["records"])
    relevance_by_key = {
        (str(item.get("source", "")), str(item.get("source_id", ""))): item
        for item in feed["records"]
    }
    publication_recency_counts: dict[str, int] = {}
    for event in changes["events"]:
        record = relevance_by_key.get(
            (str(event.get("source", "")), str(event.get("source_id", ""))),
            {},
        )
        event["priority_score"] = record.get("priority_score")
        event["query_match_status"] = record.get("query_match_status", "unscoped")
        event["query_matched_terms"] = record.get("query_matched_terms", [])
        event["query_missing_terms"] = record.get("query_missing_terms", [])
        event["discovery_status"] = (
            "first_discovered_now" if event["change"] == "new" else "source_record_updated"
        )
        event["publication_recency"] = _publication_recency(record)
        publication_recency_counts[event["publication_recency"]] = (
            publication_recency_counts.get(event["publication_recency"], 0) + 1
        )
    return {
        "query": query,
        "checked_count": feed["result_count"],
        "stored_count": store.count(),
        "change_counts": changes["counts"],
        "events": changes["events"],
        "deferred_records": feed.get("deferred_records", []),
        "deferred_count": feed.get("deferred_count", 0),
        "source_status": feed["source_status"],
        "source_errors": feed["source_errors"],
        "source_counts": feed["source_counts"],
        "query_relevance_counts": feed.get("query_relevance_counts", {}),
        "publication_recency_counts": publication_recency_counts,
        "collection_scope": feed["collection_scope"],
        "limitations": feed["limitations"] + [
            "A first-seen event means the database discovered the record for the first time; it does not mean the source published it today. publication_recency uses the source date when that date represents publication, and excludes ClinicalTrials.gov study start dates.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Shared PubMed and ClinicalTrials.gov query")
    parser.add_argument(
        "--database",
        default="data/medical_watch.sqlite3",
        help="SQLite database path (default: data/medical_watch.sqlite3)",
    )
    parser.add_argument("--retmax", type=int, default=20)
    parser.add_argument("--page-size", type=int, default=20)
    parser.add_argument("--max-trials", type=int)
    parser.add_argument("--rss-limit", type=int, default=20)
    parser.add_argument("--email", help="Optional contact email passed to NCBI")
    parser.add_argument("--output", help="Optional JSON report path")
    args = parser.parse_args()
    try:
        report = build_incremental_report(
            args.query,
            database=args.database,
            retmax=args.retmax,
            page_size=args.page_size,
            max_trials=args.max_trials,
            rss_limit=args.rss_limit,
            email=args.email,
        )
    except Exception as exc:
        print(f"Incremental medical watch failed: {exc}", file=sys.stderr)
        return 2

    report["notifications"] = send_watch_notifications(report)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
