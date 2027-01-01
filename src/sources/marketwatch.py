"""Configuration loader for explicitly configured competitor RSS feeds."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlparse


def load_marketwatch_feeds(raw: str | None = None) -> list[dict[str, str]]:
    """Load named HTTPS RSS feeds from MARKETWATCH_FEEDS JSON configuration."""
    value = os.getenv("MARKETWATCH_FEEDS", "") if raw is None else raw
    if not value.strip():
        return []
    try:
        payload: Any = json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError("MARKETWATCH_FEEDS must contain a valid JSON array") from exc
    if not isinstance(payload, list):
        raise ValueError("MARKETWATCH_FEEDS must be a JSON array")

    feeds: list[dict[str, str]] = []
    names: set[str] = set()
    for index, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"MarketWatch feed {index} must be a JSON object")
        name = str(item.get("name", "")).strip()
        url = str(item.get("url", "")).strip()
        theme = str(item.get("theme", name)).strip()
        parsed = urlparse(url)
        if not name or not theme:
            raise ValueError(f"MarketWatch feed {index} needs a name and theme")
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError(
                f"MarketWatch feed {name!r} must use a valid HTTPS URL"
            )
        if name in names:
            raise ValueError(f"Duplicate MarketWatch feed name: {name}")
        names.add(name)
        feeds.append({"name": name, "url": url, "theme": theme})
    return feeds
