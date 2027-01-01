"""Competitor monitoring from explicitly configured public RSS feeds."""

from __future__ import annotations

import os

import pandas as pd

from src.core.logger import get_logger
from src.core.scoring import tech_priority
from src.core.settings import settings
from src.sources.marketwatch import load_marketwatch_feeds
from src.sources.rss import fetch_rss_records

log = get_logger(__name__)

_MARKET_COLUMNS = ["name", "status", "funding", "regulation", "priority", "url"]


def marketwatch_agent() -> pd.DataFrame:
    """Collect public updates only from named HTTPS feeds supplied by the operator."""
    rows = []
    try:
        feeds = load_marketwatch_feeds()
    except ValueError as exc:
        log.error("Configuration MarketWatch invalide : %s", exc)
        raise

    if not feeds:
        log.warning(
            "MarketWatch non configuré : définir MARKETWATCH_FEEDS avec des flux RSS "
            "officiels vérifiables. Aucun concurrent fictif ne sera exporté."
        )

    for feed in feeds:
        try:
            records = fetch_rss_records(
                feed["url"],
                source=feed["name"],
                theme=feed["theme"],
                limit=20,
            )
        except Exception as exc:
            log.error("Flux concurrentiel indisponible (%s) : %s", feed["name"], exc)
            continue

        for record in records:
            rows.append(
                {
                    "name": feed["name"],
                    "status": record["title"],
                    "funding": "",
                    "regulation": feed["theme"],
                    "priority": min(3, tech_priority(record["title"], record["text"])),
                    "url": record["url"],
                }
            )

    df = pd.DataFrame(rows, columns=_MARKET_COLUMNS)
    df.to_csv(
        os.path.join(settings.data_dir, "market.csv"),
        index=False,
        encoding="utf-8-sig",
    )
    return df
