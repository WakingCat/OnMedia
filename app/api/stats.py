from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from datetime import date, datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from app.db.database import get_db
from app.models.models import User, Keyword, Mention, MentionMatch
from app.api.deps import get_current_user

router = APIRouter(prefix="/api/stats", tags=["Estadísticas"])


@router.get("/competitive")
def get_competitive_stats(
    date_from: date | None = None,
    date_to: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    keyword_rows = db.query(Keyword).filter(
        Keyword.user_id == current_user.id,
        Keyword.is_active == True,
    ).all()

    if not keyword_rows:
        return {
            "total": 0,
            "share_of_voice": [],
            "by_category": [],
            "sentiment": [],
        }

    local_zone = ZoneInfo("America/Asuncion")
    filters = [MentionMatch.keyword_id.in_([keyword.id for keyword in keyword_rows])]
    if date_from:
        filters.append(
            Mention.published_at
            >= datetime.combine(date_from, time.min, local_zone).astimezone(timezone.utc).replace(tzinfo=None)
        )
    if date_to:
        filters.append(
            Mention.published_at
            < datetime.combine(date_to + timedelta(days=1), time.min, local_zone)
            .astimezone(timezone.utc)
            .replace(tzinfo=None)
        )

    rows = (
        db.query(Keyword, Mention)
        .join(MentionMatch, MentionMatch.keyword_id == Keyword.id)
        .join(Mention, Mention.id == MentionMatch.mention_id)
        .filter(*filters)
        .all()
    )

    by_term = {}
    by_category = {}
    sentiment_counts = {}
    for keyword, mention in rows:
        term_entry = by_term.setdefault(
            keyword.term,
            {
                "keyword": keyword.term,
                "category": keyword.category,
                "mentions": 0,
                "positive": 0,
                "neutral": 0,
                "negative": 0,
            },
        )
        term_entry["mentions"] += 1
        sentiment_key = (mention.sentiment or "Neutro").casefold()
        if sentiment_key == "positivo":
            term_entry["positive"] += 1
        elif sentiment_key == "negativo":
            term_entry["negative"] += 1
        else:
            term_entry["neutral"] += 1

        category = keyword.category or "Marca"
        by_category[category] = by_category.get(category, 0) + 1
        sentiment_counts[mention.sentiment or "Neutro"] = (
            sentiment_counts.get(mention.sentiment or "Neutro", 0) + 1
        )

    total = len(rows)
    share_of_voice = []
    for entry in by_term.values():
        entry["share"] = round(entry["mentions"] / total * 100, 1) if total else 0
        share_of_voice.append(entry)
    share_of_voice.sort(key=lambda item: item["mentions"], reverse=True)

    return {
        "total": total,
        "share_of_voice": share_of_voice,
        "by_category": [
            {"category": category, "count": count}
            for category, count in sorted(
                by_category.items(), key=lambda item: item[1], reverse=True
            )
        ],
        "sentiment": [
            {"sentiment": sentiment, "count": count}
            for sentiment, count in sorted(
                sentiment_counts.items(), key=lambda item: item[1], reverse=True
            )
        ],
    }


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
