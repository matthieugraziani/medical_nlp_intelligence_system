"""Combine API and RSS sources into a unified medical-intelligence feed."""

from __future__ import annotations

from typing import Any

from config.sources import REG_SOURCES, TECH_SOURCES
from scripts.unified_medical_watch import _date_key, build_unified_feed
from src.core.scoring import reg_priority, tech_priority
from src.core.record_linking import link_related_records
from src.core.watch_scoring import query_match_details, score_watch_record
from src.nlp import MedicalNLP
from src.nlp.study_design import classify_study_design
from src.sources.marketwatch import load_marketwatch_feeds
from src.sources.boamp import fetch_boamp_records
from src.sources.rss import fetch_rss_records


_FDA_DEVICE_CONTEXT = (
    "medical device", "medical devices", "device", "medical equipment",
    "diagnostic", "diagnostics", "radiology", "radiological", "imaging",
    "mri", "magnetic resonance", "scanner", "saMD", "software as a medical device",
    "implant", "in vitro diagnostic", "ivd",
)
_FDA_SAFETY_CONTEXT = (
    "recall", "recalled", "safety alert", "safety communication",
    "market withdrawal", "correction", "removed from market",
    "class i", "class ii", "class iii", "adverse event",
)


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    """Check normalized whole-phrase occurrences in a source record."""
    normalized = " ".join(text.casefold().split())
    return any(" ".join(phrase.casefold().split()) in normalized for phrase in phrases)


def _fda_should_defer(record: dict[str, Any]) -> bool:
    """Defer unrelated FDA noise, while retaining device-safety notices."""
    if record.get("query_match_status") in {"exact", "partial", "unscoped"}:
        return False
    text = " ".join(
        (
            str(record.get("title", "")),
            str(record.get("text", "")),
            str(record.get("metadata", {})),
        )
    )
    has_device_context = _contains_any(text, _FDA_DEVICE_CONTEXT)
    has_safety_context = _contains_any(text, _FDA_SAFETY_CONTEXT)
    return not (has_device_context and has_safety_context)


def _enrich_rss_record(
    record: dict[str, Any],
    query: str,
    pipeline: MedicalNLP,
    *,
    category: str,
) -> dict[str, Any]:
    """Add NLP, query relevance and category-specific source signals."""
    analysis = pipeline.analyze(
        "\\n".join((record.get("title", ""), record.get("text", "")))
    )
    record["mentions"] = [
        {
            "concept_id": item.concept_id,
            "label": item.label,
            "text": item.text,
            "start": item.start,
            "end": item.end,
        }
        for item in analysis.mentions
    ]
    record["topics"] = [
        {
            "topic": item.topic,
            "matches": list(item.matches),
            "score": item.score,
        }
        for item in analysis.topics
    ]
    record["source_type"] = category

    if category == "regulatory":
        score, label = reg_priority(
            record["title"], record["text"], record["source"]
        )
        record["regulatory_priority"] = score
        record["regulatory_priority_label"] = label
    elif category in {"public_procurement", "competitor_news"}:
        record["source_priority"] = tech_priority(
            record["title"], record["text"]
        )

    record.update(score_watch_record(record, query))
    record.update(query_match_details(record, query))
    if category == "scientific_rss":
        record.update(
            classify_study_design(
                title=record.get("title", ""),
                text=record.get("text", ""),
                source=record.get("source", ""),
            )
        )
    return record


def build_full_medical_feed(
    query: str,
    *,
    retmax: int = 20,
    page_size: int = 20,
    max_trials: int | None = None,
    rss_limit: int = 20,
    email: str | None = None,
) -> dict[str, Any]:
    """Collect PubMed, trials, ArXiv, regulatory RSS and public tenders."""
    if not query.strip():
        raise ValueError("Medical watch query cannot be empty")
    if not 1 <= retmax <= 10000:
        raise ValueError("retmax must be between 1 and 10000")
    if not 1 <= page_size <= 1000:
        raise ValueError("page_size must be between 1 and 1000")
    if max_trials is not None and not 1 <= max_trials <= 10000:
        raise ValueError("max_trials must be between 1 and 10000")
    if not 1 <= rss_limit <= 1000:
        raise ValueError("rss_limit must be between 1 and 1000")

    try:
        report = build_unified_feed(
            query,
            retmax=retmax,
            page_size=page_size,
            max_trials=max_trials,
            email=email,
        )
    except RuntimeError as exc:
        report = {
            "query": query,
            "result_count": 0,
            "source_counts": {},
            "records": [],
            "source_status": {
                "PubMed": "error",
                "ClinicalTrials.gov": "error",
            },
            "source_errors": {"API sources": f"{type(exc).__name__}: {exc}"},
            "limitations": [
                "Structured API collection failed; RSS sources are still attempted."
            ],
        }
    records = list(report["records"])
    seen = {
        (str(item.get("source", "")), str(item.get("source_id", "")))
        for item in records
    }
    source_status = dict(report["source_status"])
    source_errors = dict(report["source_errors"])
    excluded_counts: dict[str, int] = {}
    deferred_records: list[dict[str, Any]] = []
    pipeline = MedicalNLP()

    def collect_group(
        source: str,
        feeds: list[dict[str, Any]],
        *,
        category: str,
    ) -> None:
        configured = [
            item for item in feeds if str(item.get("url", "")).strip()
        ]
        if not configured:
            source_status[source] = "not_configured"
            return

        successes = 0
        failures = 0
        for feed_info in configured:
            theme = str(feed_info.get("theme", source))
            url = str(feed_info["url"])
            candidate_urls = [url, *feed_info.get("fallback_urls", [])]
            items = None
            last_error: Exception | None = None
            for candidate_url in candidate_urls:
                try:
                    items = fetch_rss_records(
                        candidate_url,
                        source=source,
                        theme=theme,
                        limit=rss_limit,
                        timeout=float(feed_info.get("timeout", 20.0)),
                        max_retries=int(feed_info.get("max_retries", 2)),
                        user_agent=str(
                            feed_info.get("user_agent", "medical-nlp-intelligence-system")
                        ),
                    )
                    if candidate_url != url:
                        source_errors.pop(f"{source} / {theme}", None)
                    successes += 1
                    break
                except Exception as exc:
                    last_error = exc
                    source_errors[f"{source} / {theme}"] = (
                        f"{type(exc).__name__}: {exc}"
                    )
            if items is None:
                failures += 1
                if last_error is not None:
                    source_errors[f"{source} / {theme}"] = (
                        f"{type(last_error).__name__}: {last_error}"
                    )
                continue

            for item in items:
                key = (source, str(item["source_id"]))
                if key in seen:
                    continue
                seen.add(key)
                enriched = _enrich_rss_record(
                    item,
                    query,
                    pipeline,
                    category=category,
                )
                if source == "ArXiv" and enriched.get("query_match_status") == "unrelated":
                    excluded_counts[source] = excluded_counts.get(source, 0) + 1
                    enriched["watch_visibility"] = "secondary_review"
                    enriched["deferred_reason"] = "No query-term or supported synonym match"
                    deferred_records.append(enriched)
                    continue
                if source == "FDA" and _fda_should_defer(enriched):
                    excluded_counts[source] = excluded_counts.get(source, 0) + 1
                    enriched["watch_visibility"] = "secondary_review"
                    enriched["deferred_reason"] = (
                        "Unrelated FDA item without both medical-device and safety context"
                    )
                    deferred_records.append(enriched)
                    continue
                records.append(enriched)

        if failures and successes:
            source_status[source] = "partial"
        elif failures:
            source_status[source] = "error"
        else:
            source_status[source] = "ok"

    for source, feeds in TECH_SOURCES.items():
        if source in {"PubMed", "ClinicalTrials"}:
            continue
        collect_group(source, feeds, category="scientific_rss")

    for source, feeds in REG_SOURCES.items():
        collect_group(source, feeds, category="regulatory")

    try:
        boamp_records = fetch_boamp_records(query, limit=rss_limit)
        for item in boamp_records:
            key = ("BOAMP", str(item["source_id"]))
            if key in seen:
                continue
            seen.add(key)
            records.append(
                _enrich_rss_record(
                    item, query, pipeline, category="public_procurement"
                )
            )
        source_status["BOAMP"] = "ok"
    except Exception as exc:
        source_status["BOAMP"] = "error"
        source_errors["BOAMP"] = f"{type(exc).__name__}: {exc}"
    market_feeds = load_marketwatch_feeds()
    if not market_feeds:
        source_status["MarketWatch"] = "not_configured"
    else:
        market_statuses = []
        for feed_info in market_feeds:
            source = feed_info["name"]
            collect_group(
                source,
                [feed_info],
                category="competitor_news",
            )
            market_statuses.append(source_status[source])
        if all(status == "ok" for status in market_statuses):
            source_status["MarketWatch"] = "ok"
        elif any(status in {"ok", "partial"} for status in market_statuses):
            source_status["MarketWatch"] = "partial"
        else:
            source_status["MarketWatch"] = "error"

    for item in records:
        item.update(query_match_details(item, query))

    records = link_related_records(records)
    records.sort(
        key=lambda item: (
            int(item.get("priority_score", 0)),
            _date_key(str(item.get("date", ""))),
            str(item.get("source", "")),
            str(item.get("source_id", "")),
        ),
        reverse=True,
    )
    source_counts: dict[str, int] = {}
    for item in records:
        source = str(item.get("source", "Unknown"))
        source_counts[source] = source_counts.get(source, 0) + 1

    report["records"] = records
    report["result_count"] = len(records)
    report["source_counts"] = source_counts
    report["excluded_source_counts"] = excluded_counts
    report["deferred_records"] = deferred_records
    report["deferred_count"] = len(deferred_records)
    report["source_status"] = source_status
    report["source_errors"] = source_errors
    relevance_counts = {"exact": 0, "partial": 0, "unrelated": 0, "unscoped": 0}
    for item in records:
        status = str(item.get("query_match_status", "unscoped"))
        relevance_counts[status] = relevance_counts.get(status, 0) + 1
    report["query_relevance_counts"] = relevance_counts
    report["limitations"] = list(report["limitations"]) + [
        "RSS records come from broad publisher feeds; query_match_status distinguishes exact, partial and unrelated records. A relevance score is a triage signal, not clinical evidence.",
        "RSS sources may be unavailable, change format, or return incomplete entries; check source_status and source_errors.",
        "MarketWatch only reads operator-configured HTTPS RSS feeds; coverage depends on the configured publishers.",
        "Regulatory priority is a keyword heuristic and requires review against the original authority notice.",
        "Public procurement relevance is a lexical triage signal, not a legal or procurement assessment.",
        "ArXiv records without a query-term or supported synonym match are deferred for secondary review.",
        "FDA records without query relevance are retained for secondary review unless they contain both medical-device and safety context; this keeps potentially important device alerts visible without flooding the primary feed with unrelated recalls and general news.",
    ]
    if not any(
        status in {"ok", "partial"} for status in source_status.values()
    ):
        details = "; ".join(
            f"{source}: {message}" for source, message in source_errors.items()
        )
        raise RuntimeError(f"All configured medical watch sources failed: {details}")

    report["collection_scope"] = [
        "PubMed",
        "ClinicalTrials.gov",
        "ArXiv RSS",
        "FDA / CE-MDR / HAS / ANSM / IMDRF RSS",
        "BOAMP official OpenDataSoft API",
        "MarketWatch configured competitor RSS feeds",
    ]
    return report
