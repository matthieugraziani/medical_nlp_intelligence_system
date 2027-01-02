"""Regression tests for maintained official medical-watch feed endpoints."""

from config.sources import REG_SOURCES, TECH_SOURCES


def test_arxiv_feeds_use_the_current_official_host() -> None:
    urls = [item["url"] for item in TECH_SOURCES["ArXiv"]]
    assert len(urls) == 3
    assert all(url.startswith("https://rss.arxiv.org/rss/") for url in urls)


def test_fda_feeds_match_published_feed_categories() -> None:
    urls = {item["url"] for item in REG_SOURCES["FDA"]}
    assert urls == {
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/medwatch/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/press-releases/rss.xml",
        "https://www.fda.gov/about-fda/contact-fda/stay-informed/rss-feeds/recalls/rss.xml",
    }


def test_has_feeds_use_published_rss_endpoints() -> None:
    urls = {item["url"] for item in REG_SOURCES["HAS"]}
    assert urls == {
        "https://www.has-sante.fr/feed/Rss2.jsp?id=p_3081452",
        "https://www.has-sante.fr/feed/Rss2.jsp?id=p_3081446",
    }


def test_ansm_and_imdrf_use_documented_feed_endpoints() -> None:
    assert [item["url"] for item in REG_SOURCES["ANSM"]] == [
        "https://ansm.sante.fr/rss/actualites"
    ]
    assert {item["url"] for item in REG_SOURCES["IMDRF"]} == {
        "https://www.imdrf.org/documents.xml",
        "https://www.imdrf.org/consultations.xml",
        "https://www.imdrf.org/working-groups.xml",
        "https://www.imdrf.org/news-events/news.xml",
        "https://www.imdrf.org/news-events/events.xml",
    }
    assert all(
        item["timeout"] == 25.0 and item["max_retries"] == 1
        for item in REG_SOURCES["IMDRF"]
    )
