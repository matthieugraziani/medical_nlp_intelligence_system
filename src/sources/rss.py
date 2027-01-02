"""Reusable RSS/Atom reader for public medical-intelligence sources."""

from __future__ import annotations

import re
from html import unescape
from typing import Any

import feedparser

from src.sources.http import request_bytes


def _clean_text(value: Any) -> str:
    """Remove HTML markup and normalize whitespace from feed summaries."""
    text = unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_rss_records(
    url: str,
    *,
    source: str,
    theme: str,
    limit: int = 20,
    timeout: float = 20.0,
    max_retries: int = 2,
    user_agent: str = "medical-nlp-intelligence-system",
) -> list[dict[str, Any]]:
    """Fetch a public RSS/Atom feed and normalize its entries."""
    if not url.strip():
        raise ValueError("RSS feed URL cannot be empty")
    if not source.strip() or not theme.strip():
        raise ValueError("RSS source and theme are required")
    if not 1 <= limit <= 1000:
        raise ValueError("RSS limit must be between 1 and 1000")

    content = request_bytes(
        url,
        headers={"User-Agent": user_agent},
        timeout=timeout,
        max_retries=max_retries,
    )
    feed = feedparser.parse(content)
    if getattr(feed, "bozo", False) and not feed.entries:
        raise RuntimeError(f"Unable to parse RSS feed: {getattr(feed, 'bozo_exception', 'unknown error')}")

    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for entry in feed.entries[:limit]:
        title = _clean_text(entry.get("title", ""))
        link = str(entry.get("link", "") or "").strip()
        if not title or not link:
            continue
        source_id = str(entry.get("id", "") or link).strip()
        if source_id in seen:
            continue
        seen.add(source_id)
        summary = _clean_text(
            entry.get("summary", "")
            or entry.get("description", "")
            or " ".join(
                str(item.get("value", "")) for item in entry.get("content", [])
            )
        )
        records.append(
            {
                "source": source,
                "source_id": source_id,
                "title": title,
                "date": str(
                    entry.get("published", "")
                    or entry.get("updated", "")
                    or ""
                ),
                "text": summary,
                "url": link,
                "metadata": {
                    "theme": theme,
                    "feed_url": url,
                },
            }
        )
    return records
