import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

import requests

from app.scrapers.date_utils import extract_publication_date, parse_publication_date

TWITTER_EPOCH_MS = 1288834974657
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )
}


def _date_from_x_url(url: str):
    hostname = (urlsplit(url).hostname or "").lower()
    if hostname not in {"x.com", "twitter.com"}:
        return None
    match = re.search(r"/status/(\d+)", url)
    if not match:
        return None
    try:
        timestamp_ms = (int(match.group(1)) >> 22) + TWITTER_EPOCH_MS
        return datetime.fromtimestamp(timestamp_ms / 1000, timezone.utc)
    except (ValueError, OverflowError, OSError):
        return None


def publication_date_from_item(item: dict, url: str):
    parsed = parse_publication_date(
        item.get("date")
        or item.get("datePublished")
        or item.get("publishedAt")
        or item.get("datePublishedTime")
    )
    if parsed:
        return parsed

    parsed = _date_from_x_url(url)
    if parsed:
        return parsed

    try:
        response = requests.get(url, headers=HEADERS, timeout=8)
        if response.ok:
            return extract_publication_date(response.text)
    except requests.RequestException:
        pass
    return None
