from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, nullslast
from datetime import timezone
from zoneinfo import ZoneInfo
from app.db.database import get_db
from app.models.models import User, Keyword, Mention, MentionMatch
from app.api.deps import get_current_user
from app.schemas.schemas import KeywordCreate
from app.core.keyword_limits import validate_keyword_assignment

router = APIRouter(prefix="/api/clipping", tags=["Clipping Cliente"])

@router.get("/feed")
def get_client_feed(limit: int = 50000, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_keywords = db.query(Keyword).filter(
        Keyword.user_id == current_user.id,
        Keyword.is_active == True
    ).all()

    keywords_list = [
        {"id": k.id, "keyword": k.term, "level": k.level, "category": k.category}
        for k in user_keywords
    ]

    if not keywords_list:
        return {"alerts": [], "total": 0, "keywords": []}

    rows = (
        db.query(Mention, MentionMatch, Keyword)
        .join(MentionMatch, Mention.id == MentionMatch.mention_id)
        .join(Keyword, Keyword.id == MentionMatch.keyword_id)
        .filter(Keyword.user_id == current_user.id, Keyword.is_active == True)
        .order_by(nullslast(desc(Mention.published_at)))
        .limit(limit)
        .all()
    )

    alerts = []
    for mention, match, kw in rows:
        published_at = mention.published_at
        if published_at is not None:
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            local_published_at = published_at.astimezone(ZoneInfo("America/Asuncion"))
            display_time = local_published_at.strftime("%d/%m/%Y")
            date_value = local_published_at.date().isoformat()
        else:
            display_time = "Fecha no disponible"
            date_value = None
        alerts.append({
            "id": mention.id,
            "match_id": match.id,
            "is_read": match.is_read,
            "time": display_time,
            "published_date": date_value,
            "source": mention.source_name,
            "channel_type": (
                "SOCIAL"
                if (mention.channel_type or "").startswith("SOCIAL")
                else mention.channel_type
            ),
            "headline": mention.title,
            "summary": mention.summary,
            "link": mention.url,
            "media_url": mention.media_url,
            "sentiment": mention.sentiment,
            "keyword": kw.term.upper(),
            "level": kw.level,
            "category": kw.category
        })

    return {"alerts": alerts, "total": len(alerts), "keywords": keywords_list}

@router.post("/keywords")
def add_keyword_self(kw_in: KeywordCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Clientes pueden agregar sus propias palabras clave"""
    term = validate_keyword_assignment(db, current_user.id, kw_in.term)
    new_kw = Keyword(
        user_id=current_user.id,
        term=term,
        level=kw_in.level,
        category=kw_in.category
    )
    db.add(new_kw)
    db.commit()
    return {"status": "success", "keyword_id": new_kw.id}

@router.get("/keywords")
def list_my_keywords(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Listar mis palabras clave"""
    keywords = db.query(Keyword).filter(Keyword.user_id == current_user.id).all()
    return {
        "keywords": [
            {"id": k.id, "term": k.term, "level": k.level, "category": k.category, "is_active": k.is_active}
            for k in keywords
        ]
    }
