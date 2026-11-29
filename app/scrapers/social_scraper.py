import os
from datetime import datetime, timezone
from typing import List
import requests
from dotenv import load_dotenv
from app.core.logger import logger

load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

# SOLO cuentas oficiales de medios de Paraguay
MEDIOS_OFFICIAL_ACCOUNTS = {
    "instagram": ["abccolor", "ultimahorapy", "diariolaranacion", "diariosnt", "elnacionalpy", "5diaspy", "criticapy"],
    "tiktok": ["abccolor", "ultimahorapy", "laranacion"],
    "facebook": ["abccolor", "ultimahora.py", "laranacion"],
    "x": ["AbcColor", "UltimaHoraPy", "laranacion"]
}

SOCIAL_DOMAINS = [
    ("Instagram", "instagram.com"),
    ("X / Twitter", "x.com"),
    ("Facebook", "facebook.com"),
    ("TikTok", "tiktok.com"),
]

def build_official_query(domain: str, clean_kw: str) -> str:
    """Busca SOLO en cuentas oficiales de medios"""
    if domain == "instagram":
        accounts = "|".join([f"instagram.com/{acc}" for acc in MEDIOS_OFFICIAL_ACCOUNTS["instagram"]])
        return f'({accounts}) "{clean_kw}"'
    elif domain == "tiktok":
        accounts = "|".join([f"tiktok.com/@{acc}" for acc in MEDIOS_OFFICIAL_ACCOUNTS["tiktok"]])
        return f'({accounts}) "{clean_kw}"'
    elif domain == "facebook":
        accounts = "|".join([f"facebook.com/{acc}" for acc in MEDIOS_OFFICIAL_ACCOUNTS["facebook"]])
        return f'({accounts}) "{clean_kw}"'
    elif domain == "x":
        accounts = "|".join([f"x.com/{acc}" for acc in MEDIOS_OFFICIAL_ACCOUNTS["x"]])
        return f'({accounts}) "{clean_kw}"'
    return ""

def fetch_social_serper(keyword: str) -> List[dict]:
    alerts = []
    if not SERPER_API_KEY:
        logger.warning("⚠️ SERPER_API_KEY no encontrada")
        return alerts

    clean_kw = keyword.strip()
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    for platform_name, domain in SOCIAL_DOMAINS:
        query = build_official_query(domain, clean_kw)
        if not query:
            continue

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
                        "source_name": f"{platform_name} (Medios)",
                        "title": f"[{platform_name}] {title}",
                        "summary": snippet[:500] if snippet else title,
                        "media_url": "",
                        "published_at": datetime.now(timezone.utc)
                    })
                    logger.info(f"📱 {platform_name} (Medios): {title[:50]}")

        except Exception as e:
            logger.error(f"❌ Error en {platform_name}: {e}")

    return alerts

def fetch_all_social(active_keywords) -> List[dict]:
    """Buscar SOLO en cuentas oficiales de medios de Paraguay"""
    collected_social = []
    unique_terms = {kw.term.strip().lower() for kw in active_keywords if kw.term}
    for term in unique_terms:
        collected_social.extend(fetch_social_serper(term))
    return collected_social
