"""Tests ensuring MarketWatch only emits records from configured public feeds."""

import json
from types import SimpleNamespace

import pytest

import src.agents.marketwatch as marketwatch
from src.sources.marketwatch import load_marketwatch_feeds


def test_marketwatch_returns_empty_schema_without_configured_source(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(marketwatch, "settings", SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(marketwatch, "load_marketwatch_feeds", lambda: [])

    result = marketwatch.marketwatch_agent()

    assert result.empty
    assert list(result.columns) == [
        "name", "status", "funding", "regulation", "priority", "url"
    ]
    assert (tmp_path / "market.csv").is_file()


def test_marketwatch_collects_only_configured_feed_entries(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(marketwatch, "settings", SimpleNamespace(data_dir=tmp_path))
    monkeypatch.setattr(
        marketwatch,
        "load_marketwatch_feeds",
        lambda: [
            {
                "name": "Example MedTech",
                "url": "https://example.org/feed.xml",
                "theme": "Medical imaging",
            }
        ],
    )
    monkeypatch.setattr(
        marketwatch,
        "fetch_rss_records",
        lambda *args, **kwargs: [
            {
                "title": "MRI AI update",
                "text": "Medical imaging research",
                "url": "https://example.org/story",
            }
        ],
    )

    result = marketwatch.marketwatch_agent()

    assert len(result) == 1
    assert result.iloc[0]["name"] == "Example MedTech"
    assert result.iloc[0]["status"] == "MRI AI update"
    assert result.iloc[0]["url"] == "https://example.org/story"


def test_marketwatch_feed_loader_validates_https_and_unique_names() -> None:
    payload = [
        {"name": "A", "url": "https://example.org/feed", "theme": "AI"}
    ]
    assert load_marketwatch_feeds(json.dumps(payload)) == payload

    with pytest.raises(ValueError, match="HTTPS"):
        load_marketwatch_feeds(
            '[{"name":"A","url":"http://example.org/feed","theme":"AI"}]'
        )
    with pytest.raises(ValueError, match="Duplicate"):
        load_marketwatch_feeds(
            '[{"name":"A","url":"https://example.org/1"},'
            '{"name":"A","url":"https://example.org/2"}]'
        )
