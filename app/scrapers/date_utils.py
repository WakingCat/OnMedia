import json
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Iterable, Optional

from bs4 import BeautifulSoup


PUBLICATION_META_KEYS = (
    "article:published_time",
    "datepublished",
    "date_published",
    "publication_date",
    "publishdate",
    "pubdate",
)


def parse_publication_date(value) -> Optional[datetime]:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None

        parsed = None
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                parsed = parsedate_to_datetime(raw)
            except (TypeError, ValueError, OverflowError):
                return None
    else:
        return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    parsed = parsed.astimezone(timezone.utc)

    now = datetime.now(timezone.utc)
    if parsed.year < 2000 or parsed > now + timedelta(days=366):
        return None
    return parsed


def _json_ld_dates(value) -> Iterable[str]:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in {"datepublished", "date_published"} and isinstance(child, str):
                yield child
            elif isinstance(child, (dict, list)):
                yield from _json_ld_dates(child)
    elif isinstance(value, list):
        for child in value:
            yield from _json_ld_dates(child)


def extract_publication_date(html: str) -> Optional[datetime]:
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")
    candidates = []

    for meta in soup.find_all("meta"):
        key = (
            meta.get("property")
            or meta.get("name")
            or meta.get("itemprop")
            or ""
        ).strip().lower()
        if key in PUBLICATION_META_KEYS:
            candidates.append(meta.get("content"))

    for element in soup.select('[itemprop~="datePublished"][datetime], [itemprop~="datePublished"]'):
        candidates.append(element.get("datetime") or element.get("content") or element.get_text(" ", strip=True))

    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or script.get_text())
        except (TypeError, ValueError):
            continue
        candidates.extend(_json_ld_dates(data))

    for candidate in candidates:
        parsed = parse_publication_date(candidate)
        if parsed:
            return parsed
    return None
