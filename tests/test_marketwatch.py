"""Tests ensuring MarketWatch never emits invented competitor records."""

from types import SimpleNamespace

import src.agents.marketwatch as marketwatch


def test_marketwatch_returns_empty_schema_without_configured_source(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(marketwatch, "settings", SimpleNamespace(data_dir=tmp_path))

    result = marketwatch.marketwatch_agent()

    assert result.empty
    assert list(result.columns) == ["name", "status", "funding", "regulation", "priority"]
    assert (tmp_path / "market.csv").is_file()
