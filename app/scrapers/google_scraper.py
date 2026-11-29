import os
from datetime import datetime, timezone
from typing import List
import requests
from app.core.config import settings

GOOGLE_API_KEY = getattr(settings, "GOOGLE_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
GOOGLE_CX = getattr(settings, "GOOGLE_CX", "") or os.getenv("GOOGLE_CX", "")

# 🔴 LISTA NEGRA: Lo que ya buscan los otros scrapers (Prensa Local y Redes Sociales)
EXCLUDE_DOMAINS = [
    "abc.com.py", "ultimahora.com", "lanacion.com.py", "hoy.com.py",
    "elnacional.com.py", "5dias.com.py", "popular.com.py", "cronica.com.py",
    "adndigital.com.py", "nanduti.com.py", "monumental.com.py", "independiente.com.py",
    "megacadena.com.py", "ip.gov.py", "latribuna.com.py", "snt.com.py", "telefuturo.com.py",
    "instagram.com", "tiktok.com", "facebook.com", "x.com", "twitter.com", "youtube.com"
]

def fetch_google_search(keyword: str) -> List[dict]:
    alerts = []
    if not GOOGLE_API_KEY or not GOOGLE_CX: return alerts

    clean_kw = keyword.strip()
    query = f"{clean_kw} Paraguay"
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": GOOGLE_API_KEY,
        "cx": GOOGLE_CX,
        "q": query,
        "num": 10,
    }

    try:
        res = requests.get(url, params=params, timeout=15)
        if res.status_code == 200:
            data = res.json()
            for item in data.get("items", []):
                link = item.get("link", "").strip()
                title = item.get("title", "").strip()
                snippet = item.get("snippet", "").strip()
                
                if not link or not title: continue
                
                link_lower = link.lower()
                if any(ex in link_lower for ex in EXCLUDE_DOMAINS):
                    continue
                
                source_name = item.get("displayLink", "Página Web")
                
                # 📅 INTENTAR EXTRAER FECHA REAL DE LOS METADATOS DE GOOGLE
                pub_date = datetime.now(timezone.utc)
                metatags = item.get("pagemap", {}).get("metatags", [{}])[0]
                raw_date = metatags.get("article:published_time") or metatags.get("datepublished")
                if raw_date:
                    try:
                        clean_date = raw_date[:19].replace(' ', 'T')
                        pub_date = datetime.fromisoformat(clean_date).replace(tzinfo=timezone.utc)
                    except Exception:
                        pass
                
                alerts.append({
                    "url": link,
                    "channel_type": "WEB",
                    "source_name": source_name,
                    "title": title,
                    "summary": f"{snippet} [{clean_kw}]"[:500],
                    "media_url": "",
                    "published_at": pub_date # <--- FECHA REAL
                })
    except Exception as e:
        pass

    return alerts

def fetch_all_google(active_keywords) -> List[dict]:
    collected = []
    unique_terms = {kw.term.strip().lower() for kw in active_keywords if kw.term}
    for term in unique_terms:
        collected.extend(fetch_google_search(term))
    return collected