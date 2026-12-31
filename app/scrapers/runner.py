from datetime import datetime, timezone
from sqlalchemy.exc import IntegrityError
from app.db.database import SessionLocal
from app.models.models import Keyword, Mention, MentionMatch
from app.core.logger import logger

from app.scrapers.web_scraper import fetch_all_web
from app.scrapers.news_scraper import fetch_all_news
from app.scrapers.social_scraper import fetch_all_social
from app.scrapers.media_official_scraper import fetch_all_media_official

BRAND_BLACKLIST = ["amandau.com", "nestle.com", "recetasnestle", "gridohelados"]

def _save_alerts(db, alerts: list[dict], active_keywords: list[Keyword]) -> int:
    saved_matches = 0
    now_utc = datetime.now(timezone.utc)

    for item in alerts:
        url = (item.get("url") or "").strip()
        title = (item.get("title") or "").strip()
        if not url or not title:
            continue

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


def run_all_scrapers():
    logger.info("🔄 Iniciando ciclo de monitoreo (Internet + Noticias + Redes + Medios Oficiales)...")
    db = SessionLocal()
    try:
        active_keywords = db.query(Keyword).filter(Keyword.is_active == True).all()
        if not active_keywords:
            logger.info("ℹ️ Sin palabras clave activas para monitorear")
            return

        logger.info(f"📡 Monitoreando {len(active_keywords)} palabras clave")

        web_alerts = fetch_all_web(active_keywords)
        logger.info(f"🌐 Web: {len(web_alerts)} resultados")

        news_alerts = fetch_all_news(active_keywords, allow_international=False)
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
    except Exception as e:
        db.rollback()
        logger.error(f"❌ Error crítico en run_all_scrapers: {e}", exc_info=True)
    finally:
        db.close()
