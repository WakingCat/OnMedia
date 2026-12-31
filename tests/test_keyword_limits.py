import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.keyword_limits import validate_keyword_assignment
from app.models.models import Base, Keyword, User


def _session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def _user_with_keywords(db, count: int):
    user = User(
        email="client@test.com",
        password_hash="hash",
        company_name="Cliente",
    )
    db.add(user)
    db.flush()
    for index in range(count):
        db.add(Keyword(user_id=user.id, term=f"marca-{index}"))
    db.commit()
    return user


def test_allows_up_to_configured_active_keywords():
    db = _session()
    user = _user_with_keywords(db, settings.MAX_KEYWORDS_PER_USER - 1)

    assert validate_keyword_assignment(db, user.id, "Nueva") == "nueva"


def test_rejects_keyword_above_plan_limit():
    db = _session()
    user = _user_with_keywords(db, settings.MAX_KEYWORDS_PER_USER)

    with pytest.raises(HTTPException) as exc:
        validate_keyword_assignment(db, user.id, "Excedente")

    assert exc.value.status_code == 409
    assert str(settings.MAX_KEYWORDS_PER_USER) in exc.value.detail


def test_rejects_duplicate_term_ignoring_case():
    db = _session()
    user = _user_with_keywords(db, 1)

    with pytest.raises(HTTPException) as exc:
        validate_keyword_assignment(db, user.id, "MARCA-0")

    assert exc.value.status_code == 409


def test_inactive_keywords_do_not_consume_plan_quota():
    db = _session()
    user = _user_with_keywords(db, settings.MAX_KEYWORDS_PER_USER)
    existing = db.query(Keyword).filter(Keyword.user_id == user.id).first()
    existing.is_active = False
    db.commit()

    assert validate_keyword_assignment(db, user.id, "Nueva") == "nueva"
