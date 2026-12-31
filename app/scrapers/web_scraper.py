import os
import requests
from datetime import datetime, timezone
from typing import List
from dotenv import load_dotenv
from app.core.logger import logger

load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")

EXCLUDE_PRESS = [
    "abc.com.py", "ultimahora.com", "lanacion.com.py", "hoy.com.py",
    "elnacional.com.py", "5dias.com.py", "popular.com.py", "cronica.com.py",
    "adndigital.com.py", "nanduti.com.py", "monumental.com.py", "independiente.com.py"
]
EXCLUDE_SOCIAL = ["instagram.com", "tiktok.com", "facebook.com", "twitter.com", "x.com", "youtube.com"]

def fetch_broad_web(keyword: str) -> List[dict]:
    alerts = []
    if not SERPER_API_KEY:
        logger.warning("⚠️ SERPER_API_KEY no encontrada")
        return alerts

    clean_kw = keyword.strip()
    url = "https://google.serper.dev/search"
    headers = {"X-API-KEY": SERPER_API_KEY, "Content-Type": "application/json"}

    exclude_query = " ".join([f"-site:{domain}" for domain in EXCLUDE_PRESS[:5] + EXCLUDE_SOCIAL[:3]])
    payload = {"q": f"{clean_kw} Paraguay {exclude_query}", "gl": "py", "hl": "es", "num": 10}

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=15)
        if res.status_code == 200:
            data = res.json()
            all_results = data.get("organic", []) + data.get("news", [])

            for item in all_results:
                link = (item.get("link") or "").strip().lower()
                title = (item.get("title") or "").strip()
                snippet = (item.get("snippet") or "").strip()
                source_name = item.get("source", "Página Web")

                if not link or not title:
                    continue

                if any(press in link for press in EXCLUDE_PRESS) or any(social in link for social in EXCLUDE_SOCIAL):
                    continue

                alerts.append({
                    "url": item.get("link"),
                    "channel_type": "WEB",
                    "source_name": source_name,
                    "title": title,
                    "summary": f"{snippet} [{clean_kw}]"[:500],
                    "media_url": item.get("imageUrl") or "",
                    "published_at": datetime.now(timezone.utc)
                })
    except Exception as e:
        logger.error(f"❌ Error en Serper Web ({clean_kw}): {e}")

    return alerts

def fetch_all_web(active_keywords) -> List[dict]:
    collected = []
    unique_terms = {
        kw.term.strip().lower()
        for kw in active_keywords
        if kw.term and getattr(kw, "category", "Marca") in {"Marca", "Competencia"}
    }
    for term in unique_terms:
        collected.extend(fetch_broad_web(term))
    return collected
