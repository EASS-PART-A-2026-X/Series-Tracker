"""Pure escaping, URL validation, filtering, grouping, and visual helpers."""

import html
import string
from urllib.parse import urlsplit

import api

STATUS_OPTIONS = [
    "Plan to Watch",
    "Watching",
    "Waiting",
    "Completed",
]

FILTER_PILLS = ["All", "Watching", "Waiting", "Completed", "Plan to Watch"]

SORT_OPTIONS = [
    "Sort: Recently Updated",
    "Sort: Title (A–Z)",
    "Sort: Episode Progress",
]

STATUS_BADGE_STYLES = {
    "watching": {
        "bg": "#0D8A94",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.22)",
    },
    "waiting": {
        "bg": "#6E63C7",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.22)",
    },
    "completed": {
        "bg": "#1E824C",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.22)",
    },
    "plan to watch": {
        "bg": "#D9414E",
        "color": "#FFFFFF",
        "border": "rgba(255, 255, 255, 0.22)",
    },
}

DEFAULT_BADGE_STYLE = {
    "bg": "#3A3136",
    "color": "#FFFFFF",
    "border": "rgba(255, 255, 255, 0.22)",
}

STATUS_BADGE_ICONS = {
    "watching": (
        "<svg class='badge-ico' width='12' height='12' viewBox='0 0 24 24' fill='none' "
        "stroke='currentColor' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'>"
        "<polygon points='6,4 20,12 6,20' fill='currentColor' stroke='none'></polygon>"
        "</svg>"
    ),
    "waiting": (
        "<svg class='badge-ico' width='12' height='12' viewBox='0 0 24 24' fill='none' "
        "stroke='currentColor' stroke-width='2.3' stroke-linecap='round' stroke-linejoin='round'>"
        "<circle cx='12' cy='12' r='9'></circle>"
        "<polyline points='12 7 12 12 15.5 14'></polyline>"
        "</svg>"
    ),
    "completed": (
        "<svg class='badge-ico' width='12' height='12' viewBox='0 0 24 24' fill='none' "
        "stroke='currentColor' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'>"
        "<polyline points='20 6 9 17 4 12'></polyline>"
        "</svg>"
    ),
    "plan to watch": (
        "<svg class='badge-ico' width='12' height='12' viewBox='0 0 24 24' fill='none' "
        "stroke='currentColor' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z'></path>"
        "</svg>"
    ),
}

DEFAULT_BADGE_ICON = (
    "<svg class='badge-ico' width='12' height='12' viewBox='0 0 24 24' fill='none' "
    "stroke='currentColor' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='12' cy='12' r='4' fill='currentColor'></circle>"
    "</svg>"
)

GENRE_GRADIENTS = {
    "anime": "linear-gradient(135deg, #2B194D 0%, #5B3AA8 55%, #8B5CF6 100%)",
    "אנימה": "linear-gradient(135deg, #2B194D 0%, #5B3AA8 55%, #8B5CF6 100%)",
    "sci-fi": "linear-gradient(135deg, #162447 0%, #1F4068 55%, #2D6A9F 100%)",
    "מדע בדיוני": "linear-gradient(135deg, #162447 0%, #1F4068 55%, #2D6A9F 100%)",
    "drama": "linear-gradient(135deg, #2D1E2F 0%, #5C374C 55%, #8E4A65 100%)",
    "דרמה": "linear-gradient(135deg, #2D1E2F 0%, #5C374C 55%, #8E4A65 100%)",
    "comedy": "linear-gradient(135deg, #4A1D42 0%, #83295E 55%, #C94A6A 100%)",
    "קומדיה": "linear-gradient(135deg, #4A1D42 0%, #83295E 55%, #C94A6A 100%)",
    "thriller": "linear-gradient(135deg, #1B1B2F 0%, #3C2A4D 55%, #6B3B6E 100%)",
    "מתח": "linear-gradient(135deg, #1B1B2F 0%, #3C2A4D 55%, #6B3B6E 100%)",
    "documentary": "linear-gradient(135deg, #13313A 0%, #1E5F6E 55%, #2C8C99 100%)",
    "דוקומנטרי": "linear-gradient(135deg, #13313A 0%, #1E5F6E 55%, #2C8C99 100%)",
    "crime": "linear-gradient(135deg, #1E1B24 0%, #3D2E3B 55%, #6E4555 100%)",
    "פשע": "linear-gradient(135deg, #1E1B24 0%, #3D2E3B 55%, #6E4555 100%)",
}

FALLBACK_GRADIENTS = [
    "linear-gradient(135deg, #2D1E2F 0%, #6D3B5E 55%, #B45A76 100%)",
    "linear-gradient(135deg, #1A2238 0%, #3F4E7A 55%, #6D7DA8 100%)",
    "linear-gradient(135deg, #2B194D 0%, #5B3AA8 55%, #8B5CF6 100%)",
    "linear-gradient(135deg, #1E323D 0%, #346273 55%, #518CA0 100%)",
]

BRAND_ICON_SVG = (
    "<svg width='36' height='36' viewBox='0 0 40 40' fill='none' xmlns='http://www.w3.org/2000/svg'>"
    "<defs><linearGradient id='stBrandGrad' x1='4' y1='4' x2='36' y2='36' gradientUnits='userSpaceOnUse'>"
    "<stop offset='0%' stop-color='#F75D66'/>"
    "<stop offset='100%' stop-color='#E43E4B'/>"
    "</linearGradient></defs>"
    "<rect x='3' y='12' width='34' height='24' rx='6' fill='url(#stBrandGrad)'/>"
    "<path d='M5.5 13.5L32.5 5.5C34.2 5 36 6 36.5 7.7L37.4 10.8L4.8 20.4L3.8 16.9C3.3 15.3 4.1 13.9 5.5 13.5Z' "
    "fill='url(#stBrandGrad)'/>"
    "<path d='M11.5 11.7L14.8 10.7L12.8 17.8L9.5 18.8L11.5 11.7Z' fill='#FFFFFF' fill-opacity='0.9'/>"
    "<path d='M19.8 9.2L23.1 8.2L21.1 15.3L17.8 16.3L19.8 9.2Z' fill='#FFFFFF' fill-opacity='0.9'/>"
    "<path d='M28.1 6.7L31.4 5.7L29.4 12.8L26.1 13.8L28.1 6.7Z' fill='#FFFFFF' fill-opacity='0.9'/>"
    "<polygon points='17,20 26.5,25.2 17,30.4' fill='#FFFFFF'/>"
    "</svg>"
)

EMPTY_LIST_ICON_SVG = (
    "<svg width='26' height='26' viewBox='0 0 24 24' fill='none' "
    "stroke='#F35C63' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='2.5' y='7.5' width='19' height='13' rx='2.8'></rect>"
    "<path d='M3.2 7.8L19.8 3.2'></path>"
    "<path d='M7.8 6.5L10.3 9.2'></path>"
    "<path d='M13.6 4.9L16.1 7.6'></path>"
    "<polygon points='10,11.8 15.2,14.2 10,16.6' fill='#F35C63' stroke='none'></polygon>"
    "</svg>"
)

EMPTY_SEARCH_ICON_SVG = (
    "<svg width='25' height='25' viewBox='0 0 24 24' fill='none' "
    "stroke='#F35C63' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='11' cy='11' r='7'></circle>"
    "<line x1='20.5' y1='20.5' x2='16.2' y2='16.2'></line>"
    "<line x1='8.5' y1='11' x2='13.5' y2='11'></line>"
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


def status_badge_icon_svg(status_name: str) -> str:
    return STATUS_BADGE_ICONS.get(status_name.strip().lower(), DEFAULT_BADGE_ICON)


def card_caption(item: api.Series) -> str:
    """Return status-appropriate 1-line card description."""
    status = normalized_status(item)
    if status == "completed":
        return "Completed all episodes"
    if status == "waiting":
        return "Waiting for next season"
    notes = " ".join((item.get("notes") or "").split())
    if status == "plan to watch":
        return notes
    if notes:
        return notes
    season = int(item.get("season", 1))
    episode = int(item.get("episode", 0))
    return f"Last watched: Season {season}, Episode {episode}"


def available_genres(items: list[api.Series]) -> list[str]:
    seen: dict[str, str] = {}
    for item in items:
        raw_genre = (item.get("genre") or "").strip() or "Other"
        key = raw_genre.lower()
        if key not in seen:
            seen[key] = raw_genre
    return sorted(seen.values(), key=str.lower)


def sort_series(items: list[api.Series], sort_by: str) -> list[api.Series]:
    if sort_by == "Sort: Title (A–Z)":
        return sorted(items, key=lambda s: (s.get("title") or "").strip().lower())
    if sort_by == "Sort: Episode Progress":
        return sorted(
            items,
            key=lambda s: (
                (-1, -1)
                if normalized_status(s) == "plan to watch"
                else (int(s.get("season", 0)), int(s.get("episode", 0)))
            ),
            reverse=True,
        )
    return list(items)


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
    items: list[api.Series],
    status_filter: str,
    query: str,
    genre_filter: str = "All",
) -> list[api.Series]:
    needle = query.strip().lower()
    want_status = status_filter.strip().lower()
    want_genre = genre_filter.strip().lower()
    result: list[api.Series] = []
    for item in items:
        if want_status != "all" and normalized_status(item) != want_status:
            continue
        if want_genre != "all":
            item_genre = ((item.get("genre") or "").strip() or "Other").lower()
            if item_genre != want_genre:
                continue
        if needle:
            title_text = (item.get("title") or "").lower()
            notes_text = (item.get("notes") or "").lower()
            if needle not in title_text and needle not in notes_text:
                continue
        result.append(item)
    return result
