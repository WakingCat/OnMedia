import re
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from app.models.models import Mention, MentionMatch, Keyword

def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    return BeautifulSoup(raw_html, "html.parser").get_text(strip=True)

def match_keyword(term: str, text: str) -> bool:
    pattern = r'\b' + re.escape(term.strip().lower()) + r'\b'
    return re.search(pattern, text) is not None

def save_items_with_matches(db: Session, raw_items: list[dict], active_keywords: list[Keyword]) -> int:
    if not raw_items or not active_keywords:
        return 0

    # Ordenar palabras clave de mayor a menor longitud para evaluar frases compuestas primero
    sorted_keywords = sorted(active_keywords, key=lambda k: len(k.term), reverse=True)
    new_matches_count = 0
    seen_urls_in_batch = set()

    for item in raw_items:
        url = item.get("url", "").strip()
        if not url or url in seen_urls_in_batch:
            continue
        seen_urls_in_batch.add(url)

        content_to_check = f"{item.get('title', '')} {item.get('summary', '')}".lower()

        # Evaluar TODAS las palabras clave de TODOS los clientes (sin hacer break)
        matched_kws = [kw for kw in sorted_keywords if match_keyword(kw.term, content_to_check)]
        if not matched_kws:
            continue

        mention = db.query(Mention).filter(Mention.url == url).first()
        if not mention:
            mention = Mention(
                url=url,
                channel_type=item.get("channel_type", "PRENSA"),
                source_name=item.get("source_name", "Medio Digital"),
                title=item.get("title", "Sin titular"),
                summary=item.get("summary", ""),
                media_url=item.get("media_url"),
                sentiment=item.get("sentiment", "Neutro"),
                published_at=item.get("published_at")
            )
            db.add(mention)
            db.flush()  # Obtiene mention.id sin cerrar la transacción

        existing_kw_ids = {
            m.keyword_id for m in db.query(MentionMatch.keyword_id).filter(MentionMatch.mention_id == mention.id).all()
        }

        for kw in matched_kws:
            if kw.id not in existing_kw_ids:
                db.add(MentionMatch(mention_id=mention.id, keyword_id=kw.id))
                existing_kw_ids.add(kw.id)
                new_matches_count += 1

    db.commit()
    return new_matches_count