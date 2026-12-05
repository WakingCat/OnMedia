from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import datetime, timedelta
from app.db.database import get_db
from app.models.models import User, Keyword, Mention, MentionMatch
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/stats", tags=["Estadísticas"])

@router.get("/dashboard")
def get_dashboard_stats(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.utcnow()
    days_7_ago = now - timedelta(days=7)
    days_30_ago = now - timedelta(days=30)

    user_keywords = db.query(Keyword).filter(
        Keyword.user_id == current_user.id,
        Keyword.is_active == True
    ).all()

    if not user_keywords:
        return {
            "total_7days": 0,
            "total_30days": 0,
            "by_channel": [],
            "by_keyword": [],
            "trend_7days": [],
            "summary": "Sin palabras clave activas"
        }

    keyword_ids = [k.id for k in user_keywords]

    total_7 = db.query(func.count(Mention.id)).join(
        MentionMatch, Mention.id == MentionMatch.mention_id
    ).filter(
        MentionMatch.keyword_id.in_(keyword_ids),
        Mention.published_at >= days_7_ago
    ).scalar() or 0

    total_30 = db.query(func.count(Mention.id)).join(
        MentionMatch, Mention.id == MentionMatch.mention_id
    ).filter(
        MentionMatch.keyword_id.in_(keyword_ids),
        Mention.published_at >= days_30_ago
    ).scalar() or 0

    by_channel = db.query(
        Mention.channel_type,
        func.count(Mention.id).label("count")
    ).join(
        MentionMatch, Mention.id == MentionMatch.mention_id
    ).filter(
        MentionMatch.keyword_id.in_(keyword_ids),
        Mention.published_at >= days_7_ago
    ).group_by(Mention.channel_type).all()

    by_keyword = db.query(
        Keyword.term,
        func.count(Mention.id).label("count")
    ).join(
        MentionMatch, Keyword.id == MentionMatch.keyword_id
    ).join(
        Mention, Mention.id == MentionMatch.mention_id
    ).filter(
        Keyword.user_id == current_user.id,
        Keyword.is_active == True,
        Mention.published_at >= days_7_ago
    ).group_by(Keyword.term).order_by(func.count(Mention.id).desc()).limit(5).all()

    trend_data = []
    for i in range(7, -1, -1):
        date = now - timedelta(days=i)
        date_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        date_end = date_start + timedelta(days=1)

        count = db.query(func.count(Mention.id)).join(
            MentionMatch, Mention.id == MentionMatch.mention_id
        ).filter(
            MentionMatch.keyword_id.in_(keyword_ids),
            and_(Mention.published_at >= date_start, Mention.published_at < date_end)
        ).scalar() or 0

        trend_data.append({
            "date": date_start.strftime("%d/%m"),
            "count": count
        })

    return {
        "total_7days": total_7,
        "total_30days": total_30,
        "by_channel": [{"channel": ch or "Desconocido", "count": cnt} for ch, cnt in by_channel],
        "by_keyword": [{"keyword": kw.upper(), "count": cnt} for kw, cnt in by_keyword],
        "trend_7days": trend_data,
        "summary": f"{total_7} menciones en 7 días"
    }
