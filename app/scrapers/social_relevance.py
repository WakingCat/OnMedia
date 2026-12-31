import re
from unicodedata import normalize


FOREIGN_COUNTRIES = (
    "argentina",
    "bolivia",
    "brasil",
    "chile",
    "colombia",
    "costa rica",
    "ecuador",
    "méxico",
    "nicaragua",
    "perú",
    "uruguay",
    "venezuela",
)

PROFILE_CONTAMINATION = (
    "no photo description available",
    "product/service",
    "related pages",
    "related accounts",
    "joined ",
)


def _normalize(value: str) -> str:
    text = normalize("NFKD", value or "").encode("ascii", "ignore").decode()
    return " ".join(text.casefold().split())


def is_relevant_social_result(item: dict, keyword: str) -> bool:
    title = _normalize(item.get("title", ""))
    snippet = _normalize(item.get("snippet", ""))
    term = _normalize(keyword)
    if not term or term not in f"{title} {snippet}":
        return False

    if any(marker in snippet for marker in PROFILE_CONTAMINATION):
        return False
    if any(country in f"{title} {snippet}" for country in FOREIGN_COUNTRIES):
        return "paraguay" in f"{title} {snippet}"

    if term in title:
        return True

    primary_snippet = snippet[:180]
    if term not in primary_snippet:
        return False

    author_pattern = re.compile(
        rf"(?:photo|video) by [^·|.]*\b{re.escape(term)}\b[^·|.]*"
    )
    if author_pattern.search(primary_snippet):
        return True

    return primary_snippet.startswith(term)
