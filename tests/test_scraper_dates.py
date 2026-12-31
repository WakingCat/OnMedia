from datetime import datetime, timezone

from app.scrapers.date_utils import extract_publication_date, parse_publication_date
from app.scrapers.rss_scraper import (
    _direct_press_url,
    _is_allowed_press_url,
    _parse_pub_date,
    fetch_press_serper_news,
)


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


def test_only_accepts_direct_local_press_links():
    assert _is_allowed_press_url("https://www.abc.com.py/nacionales/noticia")
    assert _is_allowed_press_url("https://5dias.com.py/noticia")
    assert not _is_allowed_press_url(
        "https://news.google.com/rss/articles/redireccion"
    )
    assert not _is_allowed_press_url("https://sitio-extranjero.example/noticia")


def test_extracts_original_article_from_bing_redirect():
    redirect = (
        "https://www.bing.com/news/apiclick.aspx?"
        "url=https%3A%2F%2Fwww.abc.com.py%2Feconomia%2Fnoticia%2F"
    )
    assert _direct_press_url(redirect) == "https://www.abc.com.py/economia/noticia/"


def test_serper_news_requires_a_verifiable_article_date(monkeypatch):
    monkeypatch.setattr("app.scrapers.rss_scraper.SERPER_API_KEY", "key")
    monkeypatch.setattr(
        "app.scrapers.rss_scraper.requests.post",
        lambda *args, **kwargs: type(
            "Response",
            (),
            {
                "status_code": 200,
                "json": lambda self: {
                    "news": [
                        {
                            "link": "https://www.abc.com.py/noticia",
                            "title": "Noticia ABC",
                            "source": "ABC Color",
                            "date": "hace 2 horas",
                        },
                        {
                            "link": "https://news.google.com/rss/articles/noticia",
                            "title": "Redirección",
                            "source": "ABC Color",
                        },
                    ]
                },
            },
        )(),
    )
    monkeypatch.setattr(
        "app.scrapers.rss_scraper._article_publication_date",
        lambda url: None,
    )

    assert fetch_press_serper_news("helados") == []
