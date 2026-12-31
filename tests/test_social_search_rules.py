from types import SimpleNamespace

from app.scrapers.media_official_scraper import fetch_all_media_official
from app.scrapers.social_scraper import fetch_all_social
from app.scrapers.web_scraper import fetch_all_web
from app.scrapers.social_dates import publication_date_from_item
from datetime import datetime, timezone
from app.scrapers.social_relevance import is_relevant_social_result


def _keywords():
    return [
        SimpleNamespace(term="Matiris", category="Marca"),
        SimpleNamespace(term="Raid", category="Competencia"),
        SimpleNamespace(term="mosquitos", category="Sector"),
    ]


def test_general_social_search_excludes_topic_keywords(monkeypatch):
    terms = []
    monkeypatch.setattr(
        "app.scrapers.social_scraper.fetch_social_serper",
        lambda term: terms.append(term) or [],
    )

    fetch_all_social(_keywords())

    assert set(terms) == {"matiris", "raid"}
    assert "mosquitos" not in terms


def test_general_web_search_excludes_topic_keywords(monkeypatch):
    terms = []
    monkeypatch.setattr(
        "app.scrapers.web_scraper.fetch_broad_web",
        lambda term: terms.append(term) or [],
    )

    fetch_all_web(_keywords())

    assert set(terms) == {"matiris", "raid"}


def test_official_media_search_includes_brand_competitor_and_topic(monkeypatch):
    terms = []
    monkeypatch.setattr(
        "app.scrapers.media_official_scraper.fetch_media_posts",
        lambda term: terms.append(term) or [],
    )

    fetch_all_media_official(_keywords())

    assert set(terms) == {"matiris", "raid", "mosquitos"}


def test_general_social_query_targets_paraguay(monkeypatch):
    monkeypatch.setattr("app.scrapers.social_scraper.SERPER_API_KEY", "test")
    payloads = []

    class Response:
        status_code = 200

        @staticmethod
        def json():
            return {"organic": []}

    def post(url, headers, json, timeout):
        payloads.append(json)
        return Response()

    monkeypatch.setattr("app.scrapers.social_scraper.requests.post", post)

    from app.scrapers.social_scraper import fetch_social_serper

    fetch_social_serper("Matiris")

    assert len(payloads) == 4
    assert all(payload["gl"] == "py" for payload in payloads)
    assert all(payload["location"] == "Paraguay" for payload in payloads)
    assert all("Paraguay" in payload["q"] for payload in payloads)


def test_social_date_uses_serper_date(monkeypatch):
    monkeypatch.setattr(
        "app.scrapers.social_dates.requests.get",
        lambda *args, **kwargs: None,
    )
    result = publication_date_from_item(
        {"date": "2026-12-31T10:00:00-03:00"},
        "https://www.facebook.com/example/posts/1",
    )
    assert result == datetime(2026, 12, 31, 13, 0, tzinfo=timezone.utc)


def test_social_date_decodes_x_status_id():
    result = publication_date_from_item(
        {},
        "https://x.com/nanduti/status/2136831735308411105",
    )
    assert result == datetime(2026, 12, 26, 14, 29, 20, 768000, tzinfo=timezone.utc)


def test_rejects_unrelated_social_sidebar_result():
    assert not is_relevant_social_result(
        {
            "title": "Teodoro Quiñones",
            "snippet": (
                "Asadito sin ñati y una buena birrita. "
                "Matiris Paraguay. Teodoro Quiñones. PLANOS de CASAS gratis."
            ),
        },
        "Matiris",
    )


def test_rejects_foreign_brand_profile_result():
    assert not is_relevant_social_result(
        {
            "title": "Reel by Orkin Nicaragua",
            "snippet": (
                "Video by Matiris Bolivia on December 21, 2026. "
                "Pest control in Nicaragua."
            ),
        },
        "Matiris",
    )


def test_accepts_paraguayan_brand_post():
    assert is_relevant_social_result(
        {
            "title": "Prevení y protegé tu casa",
            "snippet": (
                "Photo by Matiris Paraguay on December 17, 2026. "
                "MATIRIS, aliado para prevenir alacranes."
            ),
        },
        "Matiris",
    )


def test_accepts_keyword_in_real_title():
    assert is_relevant_social_result(
        {
            "title": "MATIRIS: nuevas soluciones para el hogar",
            "snippet": "Conocé las alternativas disponibles en Paraguay.",
        },
        "Matiris",
    )
