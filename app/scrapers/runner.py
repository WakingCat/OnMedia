from datetime import datetime, timezone
import re
from threading import Lock
from unicodedata import normalize
from sqlalchemy.exc import IntegrityError
from app.db.database import SessionLocal
from app.models.models import Keyword, Mention, MentionMatch
from app.core.logger import logger

from app.scrapers.web_scraper import fetch_all_web
from app.scrapers.news_scraper import fetch_all_news
from app.scrapers.rss_scraper import fetch_all_rss
from app.scrapers.social_scraper import fetch_all_social
from app.scrapers.media_official_scraper import fetch_all_media_official
from app.scrapers.social_relevance import is_relevant_social_result

BRAND_BLACKLIST = ["amandau.com", "nestle.com", "recetasnestle", "gridohelados"]
SCRAPER_LOCK = Lock()


def is_scraper_running() -> bool:
    return SCRAPER_LOCK.locked()


def _normalized_title(title: str) -> str:
    text = normalize("NFKD", title).encode("ascii", "ignore").decode().casefold()
    return " ".join(re.sub(r"[^\w\s]", " ", text).split())


def _remove_unverifiable_google_mentions(db) -> int:
    mentions = (
        db.query(Mention)
        .filter(Mention.channel_type == "PRENSA", Mention.url.like("%news.google.com%"))
        .all()
    )
    mention_ids = {mention.id for mention in mentions}
    if mention_ids:
        db.query(MentionMatch).filter(
            MentionMatch.mention_id.in_(mention_ids)
        ).delete(synchronize_session=False)
    for mention in mentions:
        db.delete(mention)
    return len(mentions)


def _normalized_source(source_name: str) -> str:
    text = _normalized_title(source_name)
    ignored = {"diario", "paraguay", "digital", "www", "com", "py"}
    return " ".join(word for word in text.split() if word not in ignored)


def _remove_duplicate_press_mentions(db) -> int:
    groups = {}
    mentions = db.query(Mention).filter(Mention.channel_type == "PRENSA").all()
    for mention in mentions:
        key = (
            _normalized_source(mention.source_name or ""),
            _normalized_title(mention.title or ""),
        )
        if key[0] and key[1]:
            groups.setdefault(key, []).append(mention)

    removed = 0
    for group in groups.values():
        if len(group) < 2:
            continue

        group.sort(
            key=lambda mention: (
                mention.published_at is None,
                mention.published_at or datetime.max,
                mention.id,
            )
        )
        keeper = group[0]
        keeper_matches = {
            match.keyword_id
            for match in db.query(MentionMatch).filter(
                MentionMatch.mention_id == keeper.id
            ).all()
        }

        for duplicate in group[1:]:
            matches = db.query(MentionMatch).filter(
                MentionMatch.mention_id == duplicate.id
            ).all()
            for match in matches:
                if match.keyword_id in keeper_matches:
                    db.delete(match)
                else:
                    match.mention_id = keeper.id
                    keeper_matches.add(match.keyword_id)
            db.flush()
            db.delete(duplicate)
            removed += 1

    return removed


def _remove_irrelevant_social_matches(db) -> int:
    rows = (
        db.query(Mention, MentionMatch, Keyword)
        .join(MentionMatch, MentionMatch.mention_id == Mention.id)
        .join(Keyword, Keyword.id == MentionMatch.keyword_id)
        .filter(Mention.channel_type.in_(["SOCIAL", "SOCIAL_MEDIA_OFFICIAL"]))
        .all()
    )
    removed = 0
    affected_mentions = set()
    for mention, match, keyword in rows:
        item = {"title": mention.title or "", "snippet": mention.summary or ""}
        if is_relevant_social_result(item, keyword.term):
            continue
        db.delete(match)
        affected_mentions.add(mention.id)
        removed += 1

    db.flush()
    for mention_id in affected_mentions:
        has_matches = db.query(MentionMatch.id).filter(
            MentionMatch.mention_id == mention_id
        ).first()
        if not has_matches:
            mention = db.query(Mention).filter(Mention.id == mention_id).first()
            if mention:
                db.delete(mention)
    return removed


def _save_alerts(db, alerts: list[dict], active_keywords: list[Keyword]) -> int:
    saved_matches = 0
    now_utc = datetime.now(timezone.utc)
    seen_titles = set()

    for item in alerts:
        url = (item.get("url") or "").strip()
        title = (item.get("title") or "").strip()
        if not url or not title:
            continue
        title_key = _normalized_title(title)
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)

        if any(brand in url.lower() for brand in BRAND_BLACKLIST):
            continue

        try:
            with db.begin_nested():
                mention = db.query(Mention).filter(Mention.url == url).first()
                if not mention:
                    mention = Mention(
                        url=url,
                        channel_type=item.get("channel_type"),
                        source_name=item.get("source_name", "Página Web"),
                        title=title,
                        summary=(item.get("summary") or title)[:500],
                        media_url=item.get("media_url") or "",
                        published_at=item.get("published_at"),
                    )
                    db.add(mention)
                    db.flush()
                elif item.get("published_at") is not None:
                    mention.published_at = item["published_at"]

                haystack = f"{mention.title} {mention.summary}".lower()
                for kw in active_keywords:
                    term = (kw.term or "").strip().lower()
                    if not term or term not in haystack:
                        continue

                    existing_match = db.query(MentionMatch).filter(
                        MentionMatch.mention_id == mention.id,
                        MentionMatch.keyword_id == kw.id
                    ).first()

                    if not existing_match:
                        db.add(MentionMatch(
                            mention_id=mention.id,
                            keyword_id=kw.id,
                            matched_at=now_utc,
                            is_read=False
                        ))
                        db.flush()
                        saved_matches += 1

        except IntegrityError:
            db.rollback()
            continue
        except Exception as e:
            logger.warning(f"⚠️ Aviso al guardar {url}: {e}")
            continue

    return saved_matches


def run_all_scrapers() -> str:
    if not SCRAPER_LOCK.acquire(blocking=False):
        logger.warning("⏳ Se omitió un ciclo porque ya hay otro en ejecución")
        return "running"

    logger.info("🔄 Iniciando ciclo de monitoreo (Internet + Noticias + Redes + Medios Oficiales)...")
    db = SessionLocal()
    try:
        active_keywords = db.query(Keyword).filter(Keyword.is_active == True).all()
        if not active_keywords:
            logger.info("ℹ️ Sin palabras clave activas para monitorear")
            return "success"

        logger.info(f"📡 Monitoreando {len(active_keywords)} palabras clave")

        removed_mentions = _remove_unverifiable_google_mentions(db)
        if removed_mentions:
            logger.info(f"🧹 Prensa no verificable eliminada: {removed_mentions}")
        removed_duplicates = _remove_duplicate_press_mentions(db)
        if removed_duplicates:
            logger.info(f"🧹 Menciones de prensa duplicadas eliminadas: {removed_duplicates}")
        removed_social = _remove_irrelevant_social_matches(db)
        if removed_social:
            logger.info(f"🧹 Menciones sociales irrelevantes eliminadas: {removed_social}")

        web_alerts = fetch_all_web(active_keywords)
        logger.info(f"🌐 Web: {len(web_alerts)} resultados")

        news_alerts = fetch_all_news(active_keywords, allow_international=False)
        news_alerts.extend(fetch_all_rss(active_keywords))
        logger.info(f"📰 Prensa: {len(news_alerts)} resultados")

        social_alerts = fetch_all_social(active_keywords)
        logger.info(f"📱 Social (general): {len(social_alerts)} resultados")

        media_official_alerts = fetch_all_media_official(active_keywords)
        logger.info(f"📰 Medios Oficiales: {len(media_official_alerts)} resultados")

        total_new_matches = 0
        total_new_matches += _save_alerts(db, web_alerts, active_keywords)
        total_new_matches += _save_alerts(db, news_alerts, active_keywords)
        total_new_matches += _save_alerts(db, social_alerts, active_keywords)
        total_new_matches += _save_alerts(db, media_official_alerts, active_keywords)

        db.commit()
        logger.info(f"✅ Ciclo finalizado. Nuevas coincidencias: {total_new_matches}")
        return "success"
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error crítico en run_all_scrapers: {e}", exc_info=True)
        return "error"
    finally:
        db.close()
        SCRAPER_LOCK.release()
