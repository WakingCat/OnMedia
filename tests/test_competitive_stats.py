from datetime import date, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.stats import get_competitive_stats
from app.models.models import Base, Keyword, Mention, MentionMatch, User


def _session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_competitive_stats_group_by_keyword_category_and_sentiment():
    db = _session()
    user = User(
        email="iris@test.com",
        password_hash="hash",
        company_name="Iris",
    )
    own = Keyword(owner=user, term="Matiris", category="Marca")
    competitor = Keyword(owner=user, term="Raid", category="Competencia")
    topic = Keyword(owner=user, term="mosquitos", category="Sector")
    first = Mention(
        url="https://example.com/one",
        channel_type="PRENSA",
        source_name="Ejemplo",
        title="Matiris contra mosquitos",
        sentiment="Positivo",
        published_at=datetime(2026, 12, 10),
    )
    second = Mention(
        url="https://example.com/two",
        channel_type="PRENSA",
        source_name="Ejemplo",
        title="Raid",
        sentiment="Negativo",
        published_at=datetime(2026, 12, 11),
    )
    db.add_all([
        user,
        own,
        competitor,
        topic,
        first,
        second,
        MentionMatch(mention=first, keyword=own),
        MentionMatch(mention=first, keyword=topic),
        MentionMatch(mention=second, keyword=competitor),
    ])
    db.commit()

    result = get_competitive_stats(
        date_from=date(2026, 12, 1),
        date_to=date(2026, 12, 31),
        current_user=user,
        db=db,
    )

    assert result["total"] == 3
    assert {item["category"]: item["count"] for item in result["by_category"]} == {
        "Marca": 1,
        "Competencia": 1,
        "Sector": 1,
    }
    assert sum(item["mentions"] for item in result["share_of_voice"]) == 3
    assert next(
        item for item in result["share_of_voice"] if item["keyword"] == "Matiris"
    )["positive"] == 1


def test_competitive_stats_respect_date_range():
    db = _session()
    user = User(
        email="iris@test.com",
        password_hash="hash",
        company_name="Iris",
    )
    keyword = Keyword(owner=user, term="Matiris", category="Marca")
    old = Mention(
        url="https://example.com/old",
        channel_type="PRENSA",
        source_name="Ejemplo",
        title="Matiris anterior",
        published_at=datetime(2026, 11, 9),
    )
    included = Mention(
        url="https://example.com/current",
        channel_type="PRENSA",
        source_name="Ejemplo",
        title="Matiris actual",
        published_at=datetime(2026, 11, 10, 3),
    )
    db.add_all([
        user,
        keyword,
        old,
        included,
        MentionMatch(mention=old, keyword=keyword),
        MentionMatch(mention=included, keyword=keyword),
    ])
    db.commit()

    result = get_competitive_stats(
        date_from=date(2026, 11, 10),
        date_to=date(2026, 11, 10),
        current_user=user,
        db=db,
    )

    assert result["total"] == 1
