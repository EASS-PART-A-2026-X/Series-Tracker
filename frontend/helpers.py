"""Pure escaping, URL validation, filtering, grouping, and visual helpers."""

import html
import string
from urllib.parse import urlsplit

import api

STATUS_OPTIONS = [
    "Plan to Watch",
    "Watching",
    "Completed",
]

FILTER_PILLS = ["All", "Watching", "Completed", "Plan to Watch"]

STATUS_BADGE_STYLES = {
    "watching": {
        "bg": "#008489",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.18)",
    },
    "completed": {
        "bg": "#059669",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.18)",
    },
    "plan to watch": {
        "bg": "#222222",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.18)",
    },
}

DEFAULT_BADGE_STYLE = {
    "bg": "#222222",
    "color": "#FFFFFF",
    "border": "rgba(255, 255, 255, 0.18)",
}

GENRE_GRADIENTS = {
    "anime": "linear-gradient(135deg, #1E1B4B 0%, #4338CA 55%, #6366F1 100%)",
    "אנימה": "linear-gradient(135deg, #1E1B4B 0%, #4338CA 55%, #6366F1 100%)",
    "sci-fi": "linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #0284C7 100%)",
    "מדע בדיוני": "linear-gradient(135deg, #0F172A 0%, #1E3A8A 55%, #0284C7 100%)",
    "drama": "linear-gradient(135deg, #1E293B 0%, #334155 55%, #4F46E5 100%)",
    "דרמה": "linear-gradient(135deg, #1E293B 0%, #334155 55%, #4F46E5 100%)",
    "comedy": "linear-gradient(135deg, #312E81 0%, #6D28D9 55%, #8B5CF6 100%)",
    "קומדיה": "linear-gradient(135deg, #312E81 0%, #6D28D9 55%, #8B5CF6 100%)",
    "thriller": "linear-gradient(135deg, #0F172A 0%, #312E81 55%, #7C3AED 100%)",
    "מתח": "linear-gradient(135deg, #0F172A 0%, #312E81 55%, #7C3AED 100%)",
    "documentary": "linear-gradient(135deg, #0F172A 0%, #0F766E 55%, #14B8A6 100%)",
    "דוקומנטרי": "linear-gradient(135deg, #0F172A 0%, #0F766E 55%, #14B8A6 100%)",
    "crime": "linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #475569 100%)",
    "פשע": "linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #475569 100%)",
}

FALLBACK_GRADIENTS = [
    "linear-gradient(135deg, #1E1B4B 0%, #4338CA 55%, #6366F1 100%)",
    "linear-gradient(135deg, #0F172A 0%, #334155 55%, #475569 100%)",
    "linear-gradient(135deg, #172554 0%, #1D4ED8 55%, #3B82F6 100%)",
    "linear-gradient(135deg, #1E293B 0%, #4F46E5 55%, #818CF8 100%)",
]

BRAND_ICON_SVG = (
    "<svg width='32' height='32' viewBox='0 0 24 24' fill='none' "
    "stroke='#FFFFFF' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='2' y='4' width='20' height='15' rx='3'></rect>"
    "<polygon points='10,9 15,11.5 10,14' fill='#FFFFFF' stroke='none'></polygon>"
    "<line x1='8' y1='21' x2='16' y2='21'></line>"
    "</svg>"
)

MARKDOWN_ESCAPES = str.maketrans({c: "\\" + c for c in string.punctuation})

FORM_FIELD_SUFFIXES = (
    "title",
    "genre",
    "status",
    "season",
    "episode",
    "image-url",
    "notes",
)


def plain(text: str) -> str:
    """Escape Markdown so user or model text is shown, not interpreted."""
    return text.translate(MARKDOWN_ESCAPES)


def safe_html(text: str) -> str:
    """Escape user/AI text with html.escape() for HTML text and attribute contexts."""
    collapsed = " ".join(text.split())
    return html.escape(collapsed, quote=True)


def safe_image_url(url: str | None) -> str | None:
    """Allow only http:// or https:// URLs with a host and no whitespace."""
    if not url:
        return None
    cleaned = url.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return None
    parsed = urlsplit(cleaned)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None
    return cleaned


def normalized_status(item: api.Series) -> str:
    return (item.get("status") or "").strip().lower()


def status_badge_style(status_name: str) -> dict[str, str]:
    return STATUS_BADGE_STYLES.get(status_name.strip().lower(), DEFAULT_BADGE_STYLE)


def cover_gradient(genre_name: str) -> str:
    key = genre_name.strip().lower()
    if key in GENRE_GRADIENTS:
        return GENRE_GRADIENTS[key]
    idx = sum(ord(ch) for ch in key) % len(FALLBACK_GRADIENTS)
    return FALLBACK_GRADIENTS[idx]


def fallback_monogram(title: str) -> str:
    letters = "".join(ch for ch in title if ch.isalnum())
    return letters[:2].upper() or "TV"


def filter_series(
    items: list[api.Series], status_filter: str, query: str
) -> list[api.Series]:
    needle = query.strip().lower()
    want_status = status_filter.strip().lower()
    result: list[api.Series] = []
    for item in items:
        if want_status != "all" and normalized_status(item) != want_status:
            continue
        if needle:
            title_text = (item.get("title") or "").lower()
            notes_text = (item.get("notes") or "").lower()
            if needle not in title_text and needle not in notes_text:
                continue
        result.append(item)
    return result


def group_by_genre(items: list[api.Series]) -> list[tuple[str, list[api.Series]]]:
    groups: dict[str, tuple[str, list[api.Series]]] = {}
    for item in items:
        raw_genre = (item.get("genre") or "").strip() or "Other"
        key = raw_genre.lower()
        if key not in groups:
            groups[key] = (raw_genre, [])
        groups[key][1].append(item)
    return list(groups.values())
