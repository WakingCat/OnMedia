from datetime import datetime, timezone

from app.models.models import Base, Keyword, Mention, MentionMatch, User
from app.scrapers.runner import (
    SCRAPER_LOCK,
    _remove_duplicate_press_mentions,
    _remove_irrelevant_social_matches,
    _remove_unverifiable_google_mentions,
    _save_alerts,
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def _session():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def test_removes_unverifiable_google_news_mentions():
    db = _session()
    user = User(
        email="client@test.com",
        password_hash="hash",
        company_name="Cliente",
    )
    keyword = Keyword(owner=user, term="helados")
    mention = Mention(
        url="https://news.google.com/rss/articles/example",
        channel_type="PRENSA",
        source_name="5Días Paraguay",
        title="Noticia vieja",
        published_at=datetime(2026, 12, 31, 13, 0, tzinfo=timezone.utc),
    )
    match = MentionMatch(mention=mention, keyword=keyword)
    db.add_all([user, keyword, mention, match])
    db.commit()

    assert _remove_unverifiable_google_mentions(db) == 1
    db.commit()
    assert db.query(Mention).count() == 0
    assert db.query(MentionMatch).count() == 0


def test_deduplicates_equal_titles_with_different_urls_in_one_scan():
    db = _session()
    user = User(
        email="client@test.com",
        password_hash="hash",
        company_name="Cliente",
    )
    keyword = Keyword(owner=user, term="helados")
    db.add_all([user, keyword])
    db.commit()

    item = {
        "channel_type": "PRENSA",
        "source_name": "5Días",
        "title": "Tendencias del mundo de los helados",
        "summary": "helados",
        "published_at": datetime(2022, 6, 15, tzinfo=timezone.utc),
    }
    alerts = [
        {**item, "url": "https://5dias.com.py/noticia?version=1"},
        {**item, "url": "https://5dias.com.py/noticia?version=2"},
    ]

    _save_alerts(db, alerts, [keyword])
    db.commit()

    assert db.query(Mention).count() == 1
    assert db.query(MentionMatch).count() == 1


def test_merges_historical_duplicate_press_mentions_and_keeps_oldest_date():
    db = _session()
    user = User(
        email="client@test.com",
        password_hash="hash",
        company_name="Cliente",
    )
    keyword = Keyword(owner=user, term="helados")
    other_keyword = Keyword(owner=user, term="tendencias")
    first = Mention(
        url="https://5dias.com.py/noticia-a",
        channel_type="PRENSA",
        source_name="5Días Paraguay",
        title="Tendencias del mundo de los helados",
        published_at=datetime(2026, 12, 30, tzinfo=timezone.utc),
    )
    second = Mention(
        url="https://5dias.com.py/noticia-b",
        channel_type="PRENSA",
        source_name="5Días",
        title="Tendencias del mundo de los helados!",
        published_at=datetime(2022, 6, 15, tzinfo=timezone.utc),
    )
    db.add_all([
        user,
        keyword,
        other_keyword,
        first,
        second,
        MentionMatch(mention=first, keyword=keyword),
        MentionMatch(mention=first, keyword=other_keyword),
        MentionMatch(mention=second, keyword=other_keyword),
    ])
    db.commit()

    assert _remove_duplicate_press_mentions(db) == 1
    db.commit()

    remaining = db.query(Mention).one()
    assert remaining.published_at == datetime(2022, 6, 15)
    assert {match.keyword_id for match in remaining.matches} == {
        keyword.id,
        other_keyword.id,
    }


def test_manual_cycle_reports_running_when_lock_is_held():
    from app.scrapers.runner import run_all_scrapers

    SCRAPER_LOCK.acquire()
    try:
        assert run_all_scrapers() == "running"
    finally:
        SCRAPER_LOCK.release()


def test_removes_irrelevant_social_match_without_deleting_relevant_keyword():
    db = _session()
    user = User(
        email="iris@test.com",
        password_hash="hash",
        company_name="Iris",
    )
    matiris = Keyword(owner=user, term="Matiris")
    raid = Keyword(owner=user, term="Raid")
    mention = Mention(
        url="https://www.facebook.com/example/posts/1",
        channel_type="SOCIAL",
        source_name="Facebook",
        title="[Facebook] Teodoro Quiñones",
        summary="Raid lidera una campaña de prevención. Matiris Paraguay.",
    )
    db.add_all([
        user,
        matiris,
        raid,
        mention,
        MentionMatch(mention=mention, keyword=matiris),
        MentionMatch(mention=mention, keyword=raid),
    ])
    db.commit()

    assert _remove_irrelevant_social_matches(db) == 1
    db.commit()

    assert db.query(Mention).count() == 1
    assert {match.keyword_id for match in db.query(MentionMatch)} == {raid.id}
