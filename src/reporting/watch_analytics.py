"""Pure analytics helpers for the medical-watch dashboard."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from typing import Any

_MONTHS = {
    name.casefold(): number
    for number, name in enumerate(
        (
            "January", "February", "March", "April", "May", "June",
            "July", "August", "September", "October", "November", "December",
        ),
        start=1,
    )
}
_MONTHS.update({name[:3]: number for name, number in _MONTHS.items()})


def _month_key(value: Any) -> str | None:
    """Normalize common PubMed, registry, ISO and RSS dates to YYYY-MM."""
    raw = str(value or "").strip()
    if not raw:
        return None

    try:
        return date.fromisoformat(raw[:10]).strftime("%Y-%m")
    except ValueError:
        pass

    match = re.fullmatch(r"(\d{4})[- ](\d{1,2})", raw)
    if match:
        month = int(match.group(2))
        if 1 <= month <= 12:
            return f"{int(match.group(1)):04d}-{month:02d}"

    match = re.fullmatch(r"(\d{4})[- ]([A-Za-z]{3,9})", raw)
    if match:
        month = _MONTHS.get(match.group(2).casefold())
        if month:
            return f"{int(match.group(1)):04d}-{month:02d}"

    match = re.fullmatch(r"([A-Za-z]{3,9})[ ,]+(\d{4})", raw)
    if match:
        month = _MONTHS.get(match.group(1).casefold())
        if month:
            return f"{int(match.group(2)):04d}-{month:02d}"

    try:
        parsed = parsedate_to_datetime(raw)
        return parsed.strftime("%Y-%m")
    except (TypeError, ValueError, OverflowError):
        return None


def build_watch_analytics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize records by source, priority, study design and source-month."""
    sources: Counter[str] = Counter()
    priorities: Counter[str] = Counter()
    study_designs: Counter[str] = Counter()
    monthly: dict[str, Counter[str]] = defaultdict(Counter)
    linked_count = 0

    for record in records:
        source = str(record.get("source", "") or "Source inconnue")
        sources[source] += 1
        priorities[str(record.get("priority_label", "") or "Non classée")] += 1
        study_designs[
            str(record.get("study_design_label", "") or "Type non déterminé")
        ] += 1
        if record.get("related_records"):
            linked_count += 1
        month = _month_key(record.get("date", ""))
        if month:
            monthly[source][month] += 1

    monthly_by_source = {
        source: [
            {"month": month, "count": count}
            for month, count in sorted(month_counts.items())
        ]
        for source, month_counts in sorted(monthly.items())
    }
    return {
        "total_records": len(records),
        "linked_records": linked_count,
        "source_counts": dict(sorted(sources.items())),
        "priority_counts": dict(sorted(priorities.items())),
        "study_design_counts": dict(sorted(study_designs.items())),
        "monthly_by_source": monthly_by_source,
    }
