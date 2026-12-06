import os
from datetime import datetime, timezone
from typing import List
import requests
from dotenv import load_dotenv
from app.core.logger import logger

load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

SOCIAL_DOMAINS = [
    ("Instagram", "instagram.com"),
    ("X / Twitter", "x.com"),
    ("Facebook", "facebook.com"),
    ("TikTok", "tiktok.com"),
]

def fetch_social_serper(keyword: str) -> List[dict]:
    alerts = []
    if not SERPER_API_KEY:
        logger.warning("⚠️ SERPER_API_KEY no encontrada")
        return alerts

    clean_kw = keyword.strip()
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    for platform_name, domain in SOCIAL_DOMAINS:
        query = f'site:{domain} "{clean_kw}"'

        payload = {"q": query, "gl": "py", "hl": "es", "num": 10, "tbs": "qdr:w"}

        try:
            res = requests.post(url, headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                data = res.json()
                for item in data.get("organic", []):
                    link = item.get("link", "")
                    title = item.get("title", "")
                    snippet = item.get("snippet", "")

                    if not link or not title:
                        continue

                    alerts.append({
                        "url": link,
                        "channel_type": "SOCIAL",
                        "source_name": f"{platform_name}",
                        "title": f"[{platform_name}] {title}",
                        "summary": snippet[:500] if snippet else title,
                        "media_url": "",
                        "published_at": datetime.now(timezone.utc)
                    })
                    logger.info(f"📱 {platform_name}: {title[:50]}")

        except Exception as e:
            logger.error(f"❌ Error en {platform_name}: {e}")

    return alerts

def fetch_all_social(active_keywords) -> List[dict]:
    """Buscar en TODAS las redes sociales sin filtros de cuentas"""
    collected_social = []
    unique_terms = {kw.term.strip().lower() for kw in active_keywords if kw.term}
    for term in unique_terms:
        collected_social.extend(fetch_social_serper(term))
    return collected_social
