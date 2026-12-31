from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import Keyword


def validate_keyword_assignment(
    db: Session,
    user_id: int,
    term: str,
    *,
    keyword_id: int | None = None,
    activating: bool = True,
) -> str:
    normalized_term = term.strip().lower()
    if not normalized_term:
        raise HTTPException(status_code=400, detail="La palabra clave no puede estar vacía")

    duplicate = db.query(Keyword).filter(
        Keyword.user_id == user_id,
        func.lower(Keyword.term) == normalized_term,
        Keyword.id != keyword_id,
    ).first()
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="Este cliente ya tiene esa palabra clave asignada",
        )

    if activating:
        active_count = db.query(Keyword).filter(
            Keyword.user_id == user_id,
            Keyword.is_active == True,
            Keyword.id != keyword_id,
        ).count()
        if active_count >= settings.MAX_KEYWORDS_PER_USER:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"El plan permite hasta {settings.MAX_KEYWORDS_PER_USER} "
                    "palabras clave activas"
                ),
            )

    return normalized_term
