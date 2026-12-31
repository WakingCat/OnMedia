from datetime import datetime, timezone

from app.scrapers.date_utils import extract_publication_date, parse_publication_date
from app.scrapers.rss_scraper import _parse_pub_date


def test_extracts_open_graph_publication_date():
    html = """
        <meta name="date" content="2026-12-31T10:00:00-03:00">
        <meta property="article:published_time" content="2024-06-15T09:30:00-03:00">
    """

    assert extract_publication_date(html) == datetime(
        2024, 6, 15, 12, 30, tzinfo=timezone.utc
    )


def test_extracts_json_ld_publication_date_not_modified_date():
    html = """
        <script type="application/ld+json">
        {
          "@context": "https://schema.org",
          "@type": "NewsArticle",
          "datePublished": "2023-11-04T08:15:00-03:00",
          "dateModified": "2026-12-31T13:00:00-03:00"
        }
        </script>
    """

    assert extract_publication_date(html) == datetime(
        2023, 11, 4, 11, 15, tzinfo=timezone.utc
    )


def test_ignores_generic_current_date_when_publication_date_is_absent():
    html = """
        <meta name="date" content="2026-12-31T13:00:00-03:00">
        <time datetime="2026-12-31T13:00:00-03:00">Hoy</time>
    """

    assert extract_publication_date(html) is None


def test_parses_rss_date_without_using_current_time_as_fallback():
    assert _parse_pub_date("Sat, 15 Jun 2024 09:30:00 -0300") == datetime(
        2024, 6, 15, 12, 30, tzinfo=timezone.utc
    )
    assert _parse_pub_date("") is None
    assert parse_publication_date("fecha inválida") is None
