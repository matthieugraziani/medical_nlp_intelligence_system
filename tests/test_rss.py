"""Offline tests for RSS parsing and normalization."""

from src.sources.rss import fetch_rss_records


RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Test</title>
<item><title>Medical AI update</title><link>https://example.org/1</link>
<guid>item-1</guid><description><![CDATA[<p>New imaging research.</p>]]></description>
<pubDate>Mon, 01 Jan 2027 10:00:00 GMT</pubDate></item>
<item><title>Medical AI update duplicate</title><link>https://example.org/2</link>
<guid>item-1</guid></item>
</channel></rss>"""


def test_fetch_rss_records_normalizes_and_deduplicates(monkeypatch) -> None:
    monkeypatch.setattr("src.sources.rss.request_bytes", lambda *args, **kwargs: RSS)

    records = fetch_rss_records(
        "https://example.org/feed.xml",
        source="ArXiv",
        theme="Medical imaging",
        limit=10,
    )

    assert len(records) == 1
    assert records[0]["source_id"] == "item-1"
    assert records[0]["text"] == "New imaging research."
    assert records[0]["metadata"]["theme"] == "Medical imaging"
