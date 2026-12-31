import feedparser
import requests
from bs4 import BeautifulSoup
from calendar import timegm
from datetime import datetime, timezone
from typing import List

from app.scrapers.date_utils import extract_publication_date

# 🟢 LISTA BLANCA: Solo estos dominios son considerados Prensa Local
ALLOWED_PRESS = [
    "abc.com.py", "ultimahora.com", "lanacion.com.py", "hoy.com.py",
    "elnacional.com.py", "5dias.com.py", "popular.com.py", "cronica.com.py",
    "adndigital.com.py", "nanduti.com.py", "monumental.com.py", "independiente.com.py",
    "megacadena.com.py", "ip.gov.py", "latribuna.com.py", "snt.com.py", "telefuturo.com.py"
]

RSS_FEEDS = [
    ("ABC Color", "https://www.abc.com.py/arc/outboundfeeds/rss/categoria/economia/"),
    ("ABC Color", "https://www.abc.com.py/arc/outboundfeeds/rss/categoria/nacionales/"),
    ("Última Hora", "https://www.ultimahora.com/arc/outboundfeeds/rss/"),
    ("La Nación", "https://www.lanacion.com.py/arc/outboundfeeds/rss/"),
    ("5Días", "https://www.5dias.com.py/feed/"),
    ("Diario HOY", "https://www.hoy.com.py/feed/"),
    ("El Nacional", "https://www.elnacional.com.py/feed/")
]

def clean_html(raw_html):
    if not raw_html: return ""
    return BeautifulSoup(raw_html, "html.parser").get_text(strip=True)

def _entry_date(entry):
    if entry.get("published_parsed"):
        return datetime.fromtimestamp(timegm(entry.published_parsed), timezone.utc)
    return None

def _article_date(link, fallback=None):
    try:
        response = requests.get(
            link,
            timeout=10,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; OnMedia/1.0; +https://onmedia.com.py)"
            },
        )
        if response.ok:
            return extract_publication_date(response.text) or fallback
    except requests.RequestException:
        pass
    return fallback

def fetch_all_news(active_keywords, allow_international=False) -> List[dict]:
    alerts = []
    keywords_lower = [kw.term.strip().lower() for kw in active_keywords if kw.term]
    if not keywords_lower: return alerts

    # 1. Leer los RSS directos
    for source_name, url in RSS_FEEDS:
        try:
            resp = requests.get(url, timeout=10)
            parsed = feedparser.parse(resp.content)
            for entry in parsed.entries:
                title = entry.get('title', '')
                summary = clean_html(entry.get('summary', ''))
                link = entry.get('link', '')
                haystack = title.lower()
                
                for kw in keywords_lower:
                    if kw in haystack:
                        pub_date = _article_date(link, _entry_date(entry))
                        if pub_date is None:
                            continue
                        alerts.append({
                            "url": link,
                            "channel_type": "PRENSA",
                            "source_name": source_name,
                            "title": title,
                            "summary": summary[:500],
                            "media_url": "",
                            "published_at": pub_date
                        })
                        break
        except Exception:
            pass

    # 2. Leer Google News RSS
    for kw in keywords_lower:
        try:
            gn_url = f"https://news.google.com/rss/search?q={kw}+paraguay+when:60d&hl=es-419&gl=PY&ceid=PY:es-419"
            resp = requests.get(gn_url, timeout=10)
            parsed = feedparser.parse(resp.content)
            
            for entry in parsed.entries:
                title = entry.get('title', '')
                summary = clean_html(entry.get('summary', ''))
                link = entry.get('link', '')
                
                source_url = entry.get('source', {}).get('url', '') or link
                source_name = entry.get('source', {}).get('title', 'Prensa Digital')
                
                if not any(domain in source_url.lower() for domain in ALLOWED_PRESS):
                    continue
                            
                if kw in title.lower():
                    pub_date = _article_date(link, _entry_date(entry))
                    if pub_date is None:
                        continue
                    alerts.append({
                        "url": link,
                        "channel_type": "PRENSA",
                        "source_name": source_name,
                        "title": title,
                        "summary": f"{summary} [{kw}]"[:500],
                        "media_url": "",
                        "published_at": pub_date
                    })
        except Exception:
            pass

    return alerts