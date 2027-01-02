"""Run the unified medical watch and report only new or changed records."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from scripts.full_medical_watch import build_full_medical_feed
from src.sources.watch_store import MedicalWatchStore
from src.notifications.watch_alerts import send_watch_notifications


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
    for event in changes["events"]:
        record = relevance_by_key.get(
            (str(event.get("source", "")), str(event.get("source_id", ""))),
            {},
        )
        event["priority_score"] = record.get("priority_score")
        event["query_match_status"] = record.get("query_match_status", "unscoped")
        event["query_matched_terms"] = record.get("query_matched_terms", [])
        event["query_missing_terms"] = record.get("query_missing_terms", [])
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
        "collection_scope": feed["collection_scope"],
        "limitations": feed["limitations"],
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
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
