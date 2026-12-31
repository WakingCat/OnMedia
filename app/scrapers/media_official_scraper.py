import os
import requests
from typing import List
from app.core.logger import logger
from app.scrapers.social_dates import publication_date_from_item
from app.scrapers.social_relevance import is_relevant_social_result

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

MEDIOS_PARAGUAY = {
    "instagram": [
        ("ABC Color", "abccolor"),
        ("Última Hora", "ultimahorapy"),
        ("La Nación", "diariolaranacion"),
        ("Hoy", "diariosnt"),
        ("El Nacional", "elnacionalpy"),
        ("5 Días", "5diaspy"),
        ("Crítica", "criticapy"),
        ("Nandutí", "nandutipython"),
    ],
    "tiktok": [
        ("ABC Color", "abccolor"),
        ("Última Hora", "ultimahorapy"),
        ("La Nación", "laranacion"),
    ],
    "facebook": [
        ("ABC Color", "abccolor"),
        ("Última Hora", "ultimahora.py"),
        ("La Nación", "laranacion"),
    ],
    "x": [
        ("ABC Color", "AbcColor"),
        ("Última Hora", "UltimaHoraPy"),
        ("La Nación", "laranacion"),
    ]
}

def fetch_media_posts(keyword: str) -> List[dict]:
    """
    Busca posts de cuentas OFICIALES de medios de Paraguay
    que mencionen las palabras clave
    """
    alerts = []
    if not SERPER_API_KEY:
        logger.warning("⚠️ SERPER_API_KEY no encontrada")
        return alerts

    clean_kw = keyword.strip()
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    for platform, accounts in MEDIOS_PARAGUAY.items():
        if platform == "instagram":
            account_sites = [
                f"site:instagram.com/{account_id}" for _, account_id in accounts
            ]
        elif platform == "tiktok":
            account_sites = [
                f"site:tiktok.com/@{account_id}" for _, account_id in accounts
            ]
        elif platform == "facebook":
            account_sites = [
                f"site:facebook.com/{account_id}" for _, account_id in accounts
            ]
        else:
            account_sites = [
                f"site:x.com/{account_id}" for _, account_id in accounts
            ]

        query = f'"{clean_kw}" ({" OR ".join(account_sites)})'
        payload = {
            "q": query,
            "gl": "py",
            "location": "Paraguay",
            "hl": "es",
            "num": 10,
            "tbs": "qdr:w",
        }

        try:
            res = requests.post(url, headers=headers, json=payload, timeout=15)
            if res.status_code == 200:
                data = res.json()
                for item in data.get("organic", []):
                    link = item.get("link", "")
                    title = item.get("title", "")
                    snippet = item.get("snippet", "")
                    image_url = item.get("imageUrl", "")

                    if not link or not title:
                        continue
                    matched_account = next(
                        (
                            (media_name, account_id)
                            for media_name, account_id in accounts
                            if account_id.lower() in link.lower()
                        ),
                        None,
                    )
                    if matched_account is None:
                        logger.info(f"📱 Descartado fuera de cuenta oficial: {link}")
                        continue
                    if not is_relevant_social_result(item, clean_kw):
                        logger.info(f"📱 Descartado por contexto: {title[:60]}")
                        continue

                    media_name, account_id = matched_account
                    alerts.append({
                        "url": link,
                        "channel_type": "SOCIAL",
                        "source_name": f"{media_name} ({platform.upper()})",
                        "title": title,
                        "summary": snippet[:500] if snippet else title,
                        "media_url": image_url or "",
                        "published_at": publication_date_from_item(item, link),
                        "platform": platform,
                        "account": account_id,
                        "is_story": "/stories/" in link or "/story/" in link
                    })
                    logger.info(f"📱 Encontrado: {media_name} - {title[:50]}")

        except Exception as e:
            logger.error(f"❌ Error buscando {platform}: {e}")

    return alerts

def fetch_all_media_official(active_keywords) -> List[dict]:
    """Buscar posts de medios oficiales que mencionen palabras clave"""
    collected = []
    unique_terms = {kw.term.strip().lower() for kw in active_keywords if kw.term}
    for term in unique_terms:
        collected.extend(fetch_media_posts(term))
    return collected
