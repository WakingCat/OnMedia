import os
import feedparser
from typing import List
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree as ET
import requests
from app.core.config import settings
from app.scrapers.date_utils import extract_publication_date, parse_publication_date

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

ALLOWED_PRESS = (
    "abc.com.py",
    "ultimahora.com",
    "lanacion.com.py",
    "hoy.com.py",
    "elnacional.com.py",
    "5dias.com.py",
    "popular.com.py",
    "cronica.com.py",
    "adndigital.com.py",
    "nanduti.com.py",
    "monumental.com.py",
    "independiente.com.py",
    "megacadena.com.py",
    "ip.gov.py",
    "latribuna.com.py",
    "snt.com.py",
    "telefuturo.com.py",
)


def _parse_pub_date(raw_date: str):
    return parse_publication_date(raw_date)


def _article_publication_date(url: str):
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.ok:
            return extract_publication_date(response.text)
    except requests.RequestException as exc:
        print(f"⚠️ No se pudo verificar la fecha de {url}: {exc}")
    return None


def _is_allowed_press_url(url: str) -> bool:
    hostname = (urlsplit(url).hostname or "").lower().rstrip(".")
    return hostname != "news.google.com" and any(
        hostname == domain or hostname.endswith(f".{domain}")
        for domain in ALLOWED_PRESS
    )


def _direct_press_url(redirect_url: str) -> str:
    parsed = urlsplit(redirect_url)
    target = parse_qs(parsed.query).get("url", [""])[0]
    return target if target else redirect_url


def _source_display_name(source: str) -> str:
    normalized = (source or "").strip()
    names = {
        "abc color": "ABC Color",
        "www.ultimahora.com": "Última Hora",
        "ultimahora.com": "Última Hora",
        "la nación": "La Nación",
        "5días paraguay": "5Días Paraguay",
    }
    return names.get(normalized.casefold(), normalized or "Prensa Digital")


def fetch_bing_news(keyword: str) -> List[dict]:
    sites = " OR ".join(f"site:{domain}" for domain in ALLOWED_PRESS)
    params = {
        "q": f"{keyword.strip()} ({sites})",
        "format": "rss",
        "setlang": "es",
        "cc": "py",
    }
    try:
        response = requests.get(
            "https://www.bing.com/news/search",
            params=params,
            headers=HEADERS,
            timeout=20,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        print(f"⚠️ Error conexión Bing News ({keyword}): {exc}")
        return []

    alerts = []
    parsed = feedparser.parse(response.content)
    for entry in parsed.entries:
        link = _direct_press_url((entry.get("link") or "").strip())
        title = (entry.get("title") or "").strip()
        if not link or not title or not _is_allowed_press_url(link):
            continue

        published_at = _article_publication_date(link)
        if published_at is None:
            continue

        alerts.append({
            "url": link,
            "channel_type": "PRENSA",
            "source_name": _source_display_name(entry.get("news_source", "")),
            "title": title,
            "summary": (entry.get("summary") or title)[:500],
            "media_url": "",
            "published_at": published_at,
        })
    return alerts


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

            if not link or not title or not _is_allowed_press_url(link):
                continue
            published_at = _article_publication_date(link) or published_at
            if published_at is None:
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

                if not link or not title or not _is_allowed_press_url(link):
                    continue

                published_at = _article_publication_date(link) or parse_publication_date(
                    item.get("date")
                )
                if published_at is None:
                    continue

                alerts.append({
                    "url": link,
                    "channel_type": "PRENSA",
                    "source_name": source_name,
                    "title": title,
                    "summary": snippet[:500] if snippet else title,
                    "media_url": item.get("imageUrl") or "",
                    "published_at": published_at,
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

    for term in keywords_lower:
        news_items = fetch_press_serper_news(term)
        bing_items = fetch_bing_news(term)
        print(
            f"   [Prensa News:{term}] Encontrados: "
            f"{len(news_items) + len(bing_items)}"
        )
        collected.extend(news_items)
        collected.extend(bing_items)

    return collected
