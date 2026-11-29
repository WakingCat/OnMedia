import os
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import List
from xml.etree import ElementTree as ET
import requests
from app.core.config import settings

SERPER_API_KEY = getattr(settings, "SERPER_API_KEY", "") or os.getenv("SERPER_API_KEY", "")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*;q=0.8",
    "Accept-Language": "es-PY,es;q=0.9,en;q=0.8",
}

RSS_FEEDS = [
    ("Hoy", "https://www.hoy.com.py/rss"),
    ("El Nacional", "https://www.elnacional.com.py/feed/"),
]


def _parse_pub_date(raw_date: str) -> datetime:
    if not raw_date:
        return datetime.now(timezone.utc)
    try:
        dt = parsedate_to_datetime(raw_date.strip())
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return datetime.now(timezone.utc)


def fetch_rss_feed(source_name: str, feed_url: str, keywords_lower: List[str]) -> List[dict]:
    alerts = []
    try:
        resp = requests.get(feed_url, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            print(f"⚠️ RSS {source_name} respondió {resp.status_code}")
            return alerts

        root = ET.fromstring(resp.content)
        items = root.findall(".//item")
        if not items:
            items = root.findall(".//{http://www.w3.org/2005/Atom}entry")

        for item in items:
            title_el = item.find("title")
            link_el = item.find("link")
            desc_el = item.find("description")
            pub_el = item.find("pubDate")

            title = (title_el.text or "").strip() if title_el is not None else ""
            link = (link_el.text or "").strip() if link_el is not None else ""
            if not link and link_el is not None:
                link = (link_el.attrib.get("href") or "").strip()

            summary = (desc_el.text or "").strip() if desc_el is not None else title
            published_at = _parse_pub_date(pub_el.text if pub_el is not None else "")

            if not link or not title:
                continue

            haystack = f"{title} {summary}".lower()
            if keywords_lower and not any(kw in haystack for kw in keywords_lower):
                continue

            alerts.append({
                "url": link,
                "channel_type": "PRENSA",
                "source_name": source_name,
                "title": title,
                "summary": summary[:500],
                "media_url": "",
                "published_at": published_at,
            })
    except Exception as e:
        print(f"⚠️ Error leyendo RSS {source_name} ({feed_url}): {e}")

    return alerts


def fetch_press_serper_news(keyword: str) -> List[dict]:
    alerts = []
    if not SERPER_API_KEY:
        print("⚠️ SERPER_API_KEY vacía en rss_scraper.py")
        return alerts

    clean_kw = keyword.strip()
    url = "https://google.serper.dev/news"
    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "q": f"{clean_kw} Paraguay",
        "gl": "py",
        "hl": "es",
        "num": 10,
    }

    try:
        res = requests.post(url, headers=headers, json=payload, timeout=15)
        if res.status_code == 200:
            data = res.json()
            for item in data.get("news", []):
                link = (item.get("link") or "").strip()
                title = (item.get("title") or "").strip()
                snippet = (item.get("snippet") or "").strip()
                source_name = (item.get("source") or "Prensa Digital").strip()

                if not link or not title:
                    continue

                alerts.append({
                    "url": link,
                    "channel_type": "PRENSA",
                    "source_name": source_name,
                    "title": title,
                    "summary": snippet[:500] if snippet else title,
                    "media_url": item.get("imageUrl") or "",
                    "published_at": datetime.now(timezone.utc),
                })
        else:
            print(f"⚠️ Error Serper News ({clean_kw}): {res.status_code} - {res.text[:150]}")
    except Exception as e:
        print(f"⚠️ Error conexión Serper News ({clean_kw}): {e}")

    return alerts


def fetch_all_rss(active_keywords) -> List[dict]:
    keywords_lower = sorted({
        kw.term.strip().lower()
        for kw in active_keywords
        if getattr(kw, "term", None) and kw.term.strip()
    })

    if not keywords_lower:
        return []

    collected = []

    for source_name, feed_url in RSS_FEEDS:
        items = fetch_rss_feed(source_name, feed_url, keywords_lower)
        print(f"   [Prensa RSS:{source_name}] Encontrados: {len(items)}")
        collected.extend(items)

    for term in keywords_lower:
        news_items = fetch_press_serper_news(term)
        print(f"   [Prensa News:{term}] Encontrados: {len(news_items)}")
        collected.extend(news_items)

    return collected