import html
import string
from urllib.parse import urlsplit

import streamlit as st

import api

st.set_page_config(page_title="Series Tracker", page_icon="📺", layout="wide")

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700;800&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&display=swap');

/* Typography & warm light canvas */
html, body, [class*="css"] {
    font-family: 'Inter', 'Heebo', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
    background-color: #F7F7F7 !important;
}
[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
[data-testid="stStatusWidget"],
.stDeployButton,
.stAppDeployButton,
#MainMenu,
footer {
    display: none !important;
    visibility: hidden !important;
}
.block-container {
    max-width: 1140px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
}

/* Automatic bidirectional text support (Hebrew + English) */
input, textarea {
    unicode-bidi: plaintext;
    text-align: start;
}

/* Top header bar */
.st-key-top-header {
    border-bottom: 1px solid #EBEBEB !important;
    padding-bottom: 1.5rem !important;
    margin-bottom: 1.4rem !important;
}
.brand-lockup {
    display: flex;
    align-items: center;
    gap: 16px;
}
.brand-icon {
    width: 60px;
    height: 60px;
    min-width: 60px;
    border-radius: 15px;
    background-color: #FF385C;
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 4px 14px rgba(255, 56, 92, 0.28);
}
.brand-text h1 {
    font-size: 2.5rem !important;
    font-weight: 800 !important;
    color: #222222 !important;
    letter-spacing: -0.035em !important;
    line-height: 1.08 !important;
    margin: 0 !important;
    padding: 0 !important;
    white-space: nowrap !important;
}
.brand-subtitle {
    font-size: 1.12rem !important;
    font-weight: 600 !important;
    color: #717171 !important;
    margin: 5px 0 0 0 !important;
    line-height: 1.3 !important;
}

/* Inline stats pill */
.stats-pill-wrap {
    display: flex;
    align-items: center;
    justify-content: flex-start;
    height: 100%;
}
.stats-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background-color: #FFFFFF;
    border: 1px solid #EBEBEB;
    border-radius: 9999px;
    padding: 10px 20px;
    font-size: 1.02rem;
    font-weight: 500;
    color: #717171;
    white-space: nowrap;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
}
.stats-pill strong {
    color: #222222;
    font-weight: 700;
}

/* Header action buttons */
.st-key-open-ai-modal button {
    background-color: #FFF0F3 !important;
    color: #D90B38 !important;
    border: 1px solid #FFD6DF !important;
    border-radius: 9999px !important;
    font-weight: 600 !important;
    font-size: 1.05rem !important;
    padding: 0.72rem 1.4rem !important;
    min-height: 3.15rem !important;
    box-shadow: 0 2px 4px rgba(255, 56, 92, 0.08) !important;
    transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.12s ease !important;
}
.st-key-open-ai-modal button:hover {
    background-color: #FFE2E8 !important;
    border-color: #FFB8C9 !important;
    color: #B8082E !important;
}
.st-key-open-ai-modal button p {
    color: #D90B38 !important;
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

.st-key-open-add-modal button {
    background-color: #FF385C !important;
    color: #FFFFFF !important;
    border: 1px solid #FF385C !important;
    border-radius: 9999px !important;
    font-weight: 600 !important;
    font-size: 1.05rem !important;
    padding: 0.72rem 1.45rem !important;
    min-height: 3.15rem !important;
    box-shadow: 0 4px 12px rgba(255, 56, 92, 0.28) !important;
    transition: background-color 0.15s ease, border-color 0.15s ease, transform 0.12s ease !important;
}
.st-key-open-add-modal button:hover {
    background-color: #E31C5F !important;
    border-color: #E31C5F !important;
    color: #FFFFFF !important;
}
.st-key-open-add-modal button p {
    color: #FFFFFF !important;
    font-size: 1.05rem !important;
    font-weight: 600 !important;
    white-space: nowrap !important;
}

/* Filter bar: Status pills & Search */
.st-key-filter-bar {
    margin-bottom: 0.9rem !important;
}
.st-key-status-filter [data-testid="stButtonGroup"] {
    gap: 0.55rem !important;
}
.st-key-status-filter button {
    border-radius: 9999px !important;
    font-size: 0.92rem !important;
    font-weight: 500 !important;
    padding: 0.38rem 1.1rem !important;
    min-height: 2.3rem !important;
    background-color: #FFFFFF !important;
    color: #484848 !important;
    border: 1px solid #EBEBEB !important;
    transition: all 0.15s ease !important;
}
.st-key-status-filter button p {
    font-size: 0.92rem !important;
    font-weight: 500 !important;
    color: #484848 !important;
}
.st-key-status-filter button:hover {
    background-color: #FFF0F3 !important;
    border-color: #FFD6DF !important;
    color: #D90B38 !important;
}
.st-key-status-filter button:hover p {
    color: #D90B38 !important;
}
.st-key-status-filter button[data-selected],
.st-key-status-filter button[data-selected]:hover,
.st-key-status-filter button[data-selected="true"],
.st-key-status-filter button[data-selected="true"]:hover,
.st-key-status-filter button[data-testid="stBaseButton-pillsActive"],
.st-key-status-filter button[kind="pillsActive"],
.st-key-status-filter button[aria-pressed="true"],
.st-key-status-filter button[aria-checked="true"],
.st-key-status-filter button[aria-selected="true"] {
    background-color: #FF385C !important;
    color: #FFFFFF !important;
    border-color: #FF385C !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 8px rgba(255, 56, 92, 0.28) !important;
}
.st-key-status-filter button[data-selected]:hover,
.st-key-status-filter button[data-selected="true"]:hover {
    background-color: #E31C5F !important;
    border-color: #E31C5F !important;
}
.st-key-status-filter button[data-selected] *,
.st-key-status-filter button[data-selected]:hover *,
.st-key-status-filter button[data-selected="true"] *,
.st-key-status-filter button[data-selected="true"]:hover *,
.st-key-status-filter button[data-testid="stBaseButton-pillsActive"] *,
.st-key-status-filter button[kind="pillsActive"] *,
.st-key-status-filter button[aria-pressed="true"] *,
.st-key-status-filter button[aria-checked="true"] *,
.st-key-status-filter button[aria-selected="true"] * {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

.st-key-search-query [data-baseweb="input"] {
    background-color: #FFFFFF !important;
    border: 1px solid #EBEBEB !important;
    border-radius: 9999px !important;
    padding-left: 0.45rem !important;
    min-height: 2.4rem !important;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04) !important;
}
.st-key-search-query [data-baseweb="input"]:focus-within {
    border-color: #FF385C !important;
    box-shadow: 0 0 0 2px rgba(255, 56, 92, 0.16) !important;
}
.st-key-search-query input {
    font-size: 0.92rem !important;
    color: #222222 !important;
}

/* Genre heading */
[class*="st-key-genre-heading-"] {
    margin-top: 1.5rem !important;
    margin-bottom: 0.55rem !important;
}
[class*="st-key-genre-heading-"] h4 {
    font-size: 1.45rem !important;
    font-weight: 800 !important;
    color: #222222 !important;
    letter-spacing: -0.025em !important;
    line-height: 1.2 !important;
    margin: 0 !important;
    padding: 0 !important;
}
[class*="st-key-genre-heading-"] h4 span {
    font-size: 1rem !important;
    font-weight: 500 !important;
    letter-spacing: 0 !important;
    color: #717171 !important;
}

/* Poster cards */
[class*="st-key-series-card-"] {
    background-color: #FFFFFF !important;
    border: 1px solid #EBEBEB !important;
    border-radius: 16px !important;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06) !important;
    padding: 0 !important;
    overflow: hidden !important;
    width: 100% !important;
    transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 0.2s cubic-bezier(0.22, 1, 0.36, 1),
                border-color 0.2s ease !important;
    margin-bottom: 0.75rem !important;
}
[class*="st-key-series-card-"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    padding: 0 !important;
    border: none !important;
    overflow: hidden !important;
}
[class*="st-key-series-card-"]:hover {
    border-color: #DDDDDD !important;
    box-shadow: 0 14px 28px rgba(0, 0, 0, 0.11), 0 4px 10px rgba(0, 0, 0, 0.04) !important;
    transform: translateY(-4px) !important;
}
[class*="st-key-series-card-"] > [data-testid="stVerticalBlock"],
[class*="st-key-series-card-"] > div[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] {
    gap: 0 !important;
}
[class*="st-key-series-card-"] [data-testid="stMarkdownContainer"] {
    width: 100% !important;
}

/* Compact edge-to-edge poster cover with CSS gradient fallback & status badge */
.poster-cover {
    position: relative;
    display: block;
    width: 100%;
    height: 260px;
    overflow: hidden;
    margin: 0;
    padding: 0;
}
.poster-cover::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: 1;
    background: linear-gradient(180deg, rgba(15, 23, 42, 0.30) 0%, rgba(15, 23, 42, 0.0) 35%, rgba(15, 23, 42, 0.22) 100%);
    pointer-events: none;
}
.poster-cover .poster-img,
[data-testid="stMarkdownContainer"] .poster-cover img.poster-img {
    position: absolute !important;
    inset: 0 !important;
    width: 100% !important;
    height: 100% !important;
    max-width: none !important;
    max-height: none !important;
    object-fit: cover !important;
    object-position: center top !important;
    display: block !important;
    margin: 0 !important;
    border-radius: 0 !important;
}
.poster-fallback-mark {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: rgba(255, 255, 255, 0.26);
    text-transform: uppercase;
    user-select: none;
}
.card-status-badge {
    position: absolute;
    top: 12px;
    right: 12px;
    z-index: 3;
    font-size: 0.78rem;
    font-weight: 700;
    line-height: 1.25;
    padding: 5px 12px;
    border-radius: 9999px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.25);
    max-width: calc(100% - 24px);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}

/* Card inner body */
[class*="st-key-card-body-"] {
    padding: 0.9rem 1.05rem 0.35rem 1.05rem !important;
}
[class*="st-key-card-body-"] > [data-testid="stVerticalBlock"] {
    gap: 0.28rem !important;
}
[class*="st-key-card-body-"] [data-testid="stElementContainer"],
[class*="st-key-card-body-"] [data-testid="stHorizontalBlock"] {
    margin-bottom: 0 !important;
    padding-bottom: 0 !important;
}
[class*="st-key-card-title-"] p {
    font-size: 1.2rem !important;
    font-weight: 700 !important;
    color: #222222 !important;
    letter-spacing: -0.015em !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    margin: 0 !important;
    line-height: 1.3 !important;
    unicode-bidi: plaintext;
}
.card-progress {
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 0.96rem;
    font-weight: 600;
    color: #484848;
    letter-spacing: 0.03em;
    line-height: 1.35;
}
[class*="st-key-inc-ep-"] button {
    border-radius: 9999px !important;
    background-color: #FFFFFF !important;
    border: 1px solid #DDDDDD !important;
    color: #222222 !important;
    font-family: 'JetBrains Mono', ui-monospace, monospace !important;
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    min-height: 2rem !important;
    padding: 0.15rem 0.65rem !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04) !important;
    transition: all 0.15s ease !important;
}
[class*="st-key-inc-ep-"] button:hover:not(:disabled) {
    border-color: #FFB8C9 !important;
    background-color: #FFF0F3 !important;
    color: #D90B38 !important;
    box-shadow: 0 2px 6px rgba(255, 56, 92, 0.16) !important;
    transform: translateY(-1px) !important;
}
[class*="st-key-inc-ep-"] button:hover:not(:disabled) p {
    color: #D90B38 !important;
}
[class*="st-key-inc-ep-"] button p {
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: #222222 !important;
}

[class*="st-key-card-note-"] p {
    font-size: 0.9rem !important;
    color: #717171 !important;
    white-space: nowrap !important;
    overflow: hidden !important;
    text-overflow: ellipsis !important;
    margin: 0.05rem 0 0.2rem 0 !important;
    min-height: 1.25rem !important;
    line-height: 1.4 !important;
    unicode-bidi: plaintext;
}

/* Subtle footer bar for Edit / Delete */
.card-divider {
    border-top: 1px solid #EBEBEB;
    margin: 0.1rem 0 0.1rem 0;
}
[class*="st-key-edit-btn-"] button,
[class*="st-key-delete-btn-"] button {
    min-height: 1.8rem !important;
    padding: 0.15rem 0.35rem !important;
    color: #717171 !important;
    border-radius: 8px !important;
}
[class*="st-key-edit-btn-"] button:hover {
    color: #222222 !important;
    background-color: #F7F7F7 !important;
}
[class*="st-key-delete-btn-"] button:hover {
    color: #D90B38 !important;
    background-color: #FFF0F3 !important;
}

/* Dialog / Modal styling */
[data-testid="stDialog"] [data-testid="stForm"] {
    background-color: #FFFFFF !important;
    border: 1px solid #EBEBEB !important;
    border-radius: 12px !important;
    padding: 1rem !important;
}
[data-testid="stDialog"] button[kind="primaryFormSubmit"] {
    background-color: #FF385C !important;
    border-color: #FF385C !important;
    color: #FFFFFF !important;
    border-radius: 9999px !important;
    font-weight: 600 !important;
}
[data-testid="stDialog"] button[kind="primaryFormSubmit"]:hover {
    background-color: #E31C5F !important;
    border-color: #E31C5F !important;
}
[class*="st-key-delete-"] button[kind="secondaryFormSubmit"] {
    border: 1px solid #FCA5A5 !important;
    color: #DC2626 !important;
    background-color: #FEF2F2 !important;
    border-radius: 9999px !important;
    font-weight: 500 !important;
}
[class*="st-key-delete-"] button[kind="secondaryFormSubmit"]:hover {
    border-color: #EF4444 !important;
    color: #B91C1C !important;
    background-color: #FEE2E2 !important;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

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


def plain(text: str) -> str:
    """Escape Markdown so user or model text is shown, not interpreted."""
    return text.translate(MARKDOWN_ESCAPES)


def safe_html(text: str) -> str:
    """Escape user/AI text via plain() and html.escape() for HTML rendering."""
    collapsed = " ".join(text.split())
    return html.escape(plain(collapsed), quote=True)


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


def close_modal() -> None:
    st.session_state.pop("active_modal", None)


def notify(message: str) -> None:
    """Remember a success message, close any modal, and rerun for fresh data."""
    st.session_state.pop("active_modal", None)
    st.session_state["notice"] = message
    st.rerun()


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


def series_fields(key: str, item: api.Series | None = None) -> dict:
    """Draw series form inputs and return a backend-ready payload dict."""
    s: dict = dict(item) if item else {}
    title = st.text_input(
        "Title",
        s.get("title", ""),
        max_chars=200,
        required=True,
        placeholder="e.g. Severance",
        key=f"{key}-title",
    )
    col_genre, col_status = st.columns(2)
    with col_genre:
        genre = st.text_input(
            "Genre",
            s.get("genre", ""),
            max_chars=100,
            placeholder="e.g. Sci-Fi, Drama, Anime",
            key=f"{key}-genre",
        )
    with col_status:
        current_status = s.get("status") or "Watching"
        options = (
            STATUS_OPTIONS
            if current_status in STATUS_OPTIONS
            else [*STATUS_OPTIONS, current_status]
        )
        status = st.selectbox(
            "Status",
            options,
            index=options.index(current_status),
            key=f"{key}-status",
        )

    col_season, col_episode = st.columns(2)
    with col_season:
        season = st.number_input(
            "Season",
            min_value=0,
            max_value=500,
            value=int(s.get("season", 1)),
            step=1,
            key=f"{key}-season",
        )
    with col_episode:
        episode = st.number_input(
            "Episode",
            min_value=0,
            max_value=5000,
            value=int(s.get("episode", 0)),
            step=1,
            key=f"{key}-episode",
        )

    image_url_raw = st.text_input(
        "Cover Image URL (optional)",
        s.get("image_url") or "",
        max_chars=2048,
        placeholder="https://example.com/poster.jpg",
        key=f"{key}-image-url",
    )

    notes = st.text_area(
        "Notes",
        s.get("notes") or "",
        max_chars=2000,
        placeholder="Airing schedule, streaming platform, or exact stopping point...",
        key=f"{key}-notes",
    )

    payload: dict = {
        "title": title,
        "genre": genre,
        "season": season,
        "episode": episode,
        "status": status,
        "notes": notes,
    }
    cleaned_url = image_url_raw.strip()
    if cleaned_url:
        payload["image_url"] = cleaned_url
    elif item is not None:
        payload["image_url"] = None
    return payload


@st.dialog("Add Series", on_dismiss=close_modal)
def add_series_dialog() -> None:
    st.caption(
        "Add a TV series or anime manually. Provide an optional http(s) cover image URL "
        "or leave it blank for an automatic gradient cover."
    )
    with st.form("add"):
        new_item = series_fields("add")
        submitted = st.form_submit_button(
            "Add series", key="add-submit", width="stretch", type="primary"
        )
        if submitted and not new_item["title"].strip():
            st.warning("Give the series a title before saving.")
        elif submitted:
            try:
                created = api.create_series(new_item)
            except api.BackendError as exc:
                st.error(str(exc))
            else:
                for suffix in (
                    "title",
                    "genre",
                    "status",
                    "season",
                    "episode",
                    "image-url",
                    "notes",
                ):
                    st.session_state.pop(f"add-{suffix}", None)
                notify(f"Added {plain(created['title'])}.")


@st.dialog("Quick Add with AI", on_dismiss=close_modal)
def quick_add_ai_dialog() -> None:
    st.caption(
        "Paste free-form notes about a TV series or anime. The AI service extracts "
        "title, genre, season, episode, status, and watch notes automatically."
    )
    st.caption(
        "Example: *Watching Severance S2E8 on Apple TV+ — Lumon floor theories getting wild.*"
    )
    with st.form("paste"):
        text = st.text_area(
            "Series text",
            height=165,
            max_chars=5000,
            key="paste-text",
            placeholder="Paste a note, airing schedule, or stopping point here...",
        )
        if st.form_submit_button(
            "Extract with AI", key="paste-submit", width="stretch", type="primary"
        ):
            try:
                with st.spinner("Asking the AI service..."):
                    created = api.create_from_text(text)
            except api.BackendError as exc:
                st.error(str(exc))
            else:
                st.session_state.pop("paste-text", None)
                notify(f"Added {plain(created['title'])} from your text.")


@st.dialog("Edit Series", on_dismiss=close_modal)
def edit_series_dialog(item: api.Series) -> None:
    sid = item["id"]
    title_safe = plain(item["title"])
    with st.form(f"edit-{sid}"):
        changes = series_fields(f"edit-{sid}", item)
        save_col, delete_col = st.columns(2)
        save = save_col.form_submit_button(
            "Save changes", key=f"save-{sid}", width="stretch", type="primary"
        )
        delete = delete_col.form_submit_button(
            "Delete", key=f"delete-{sid}", width="stretch"
        )
        try:
            if save:
                api.update_series(sid, changes)
                notify(f"Saved {plain(changes['title'])}.")
            if delete:
                api.delete_series(sid)
                notify(f"Deleted {title_safe}.")
        except api.BackendError as exc:
            st.error(str(exc))


def render_header(series_list: list[api.Series] | None) -> None:
    brand_html = (
        "<div class='brand-lockup'>"
        f"<div class='brand-icon'>{BRAND_ICON_SVG}</div>"
        "<div class='brand-text'>"
        "<h1>Series Tracker</h1>"
        "<p class='brand-subtitle'>Track your TV series watch progress.</p>"
        "</div>"
        "</div>"
    )
    with st.container(key="top-header"):
        if series_list is None:
            st.markdown(brand_html, unsafe_allow_html=True)
            return

        total = len(series_list)
        watching = sum(1 for s in series_list if normalized_status(s) == "watching")
        completed = sum(1 for s in series_list if normalized_status(s) == "completed")
        stats_html = (
            "<div class='stats-pill-wrap'>"
            "<span class='stats-pill'>"
            f"<strong>{total} Total</strong> &middot; "
            f"{watching} Watching &middot; "
            f"{completed} Completed"
            "</span>"
            "</div>"
        )

        brand_col, stats_col, ai_col, add_col = st.columns(
            [3.5, 2.75, 2.05, 1.55], vertical_alignment="center"
        )
        with brand_col:
            st.markdown(brand_html, unsafe_allow_html=True)
        with stats_col:
            st.markdown(stats_html, unsafe_allow_html=True)
        with ai_col:
            if st.button(
                "✨ Quick Add with AI",
                key="open-ai-modal",
                width="stretch",
            ):
                st.session_state["active_modal"] = "ai"
        with add_col:
            if st.button(
                "+ Add Series",
                key="open-add-modal",
                width="stretch",
            ):
                st.session_state["active_modal"] = "add"


def render_poster_card(item: api.Series) -> None:
    sid = item["id"]
    title = item.get("title") or "Untitled"
    genre = item.get("genre") or "Other"
    status_name = item.get("status") or "Watching"
    season = int(item.get("season", 1))
    episode = int(item.get("episode", 0))
    notes = (item.get("notes") or "").strip()

    gradient = cover_gradient(genre)
    badge = status_badge_style(status_name)
    status_escaped = safe_html(status_name)
    valid_url = safe_image_url(item.get("image_url"))
    if valid_url:
        img_src = html.escape(valid_url, quote=True)
        img_alt = safe_html(title)
        cover_inner = (
            f"<img class='poster-img' src='{img_src}' alt='{img_alt}' loading='lazy' />"
        )
    else:
        monogram = safe_html(fallback_monogram(title))
        cover_inner = f"<span class='poster-fallback-mark'>{monogram}</span>"

    poster_html = (
        f"<div class='poster-cover' style='background: {gradient};'>"
        f"{cover_inner}"
        f"<span class='card-status-badge' style='background: {badge['bg']}; "
        f"color: {badge['color']}; border: 1px solid {badge['border']};'>"
        f"{status_escaped}</span>"
        "</div>"
    )

    with st.container(border=True, key=f"series-card-{sid}"):
        st.markdown(poster_html, unsafe_allow_html=True)
        with st.container(key=f"card-body-{sid}"):
            with st.container(key=f"card-title-{sid}"):
                st.markdown(plain(title))

            prog_col, plus_col = st.columns([3.3, 1.1], vertical_alignment="center")
            with prog_col:
                st.markdown(
                    f"<div class='card-progress'>S{season:02d} &middot; E{episode:02d}</div>",
                    unsafe_allow_html=True,
                )
            with plus_col:
                if st.button(
                    "+1",
                    key=f"inc-ep-{sid}",
                    width="stretch",
                    disabled=episode >= 5000,
                    help=f"Mark episode {episode + 1} watched",
                ):
                    try:
                        updated = api.update_series(
                            sid, {"episode": min(episode + 1, 5000)}
                        )
                    except api.BackendError as exc:
                        st.error(str(exc))
                    else:
                        notify(
                            f"Updated {plain(updated['title'])} to "
                            f"S{updated['season']}E{updated['episode']}."
                        )

            with st.container(key=f"card-note-{sid}"):
                note_line = " ".join(notes.split())
                st.markdown(plain(note_line) if note_line else "\u00a0")

            st.markdown("<div class='card-divider'></div>", unsafe_allow_html=True)

            _, edit_col, del_col = st.columns(
                [3.8, 0.7, 0.7], vertical_alignment="center"
            )
            with edit_col:
                if st.button(
                    "",
                    icon=":material/edit:",
                    key=f"edit-btn-{sid}",
                    type="tertiary",
                    help=f"Edit {plain(title)}",
                    width="stretch",
                ):
                    st.session_state["active_modal"] = ("edit", sid)
            with del_col:
                if st.button(
                    "",
                    icon=":material/delete:",
                    key=f"delete-btn-{sid}",
                    type="tertiary",
                    help=f"Delete {plain(title)}",
                    width="stretch",
                ):
                    try:
                        api.delete_series(sid)
                    except api.BackendError as exc:
                        st.error(str(exc))
                    else:
                        notify(f"Deleted {plain(title)}.")


try:
    with st.spinner("Loading series..."):
        series_list = api.list_series()
except api.BackendError as exc:
    render_header(None)
    st.error(str(exc))
    st.stop()

render_header(series_list)

if notice := st.session_state.pop("notice", None):
    st.success(notice)

with st.container(key="filter-bar"):
    pill_col, search_col = st.columns([3.1, 1.4], vertical_alignment="center")
    with pill_col:
        selected_status = (
            st.pills(
                "Filter by status",
                FILTER_PILLS,
                default="All",
                required=True,
                label_visibility="collapsed",
                key="status-filter",
            )
            or "All"
        )
    with search_col:
        search_query = st.text_input(
            "Search title or notes",
            placeholder="🔍 Search title or notes...",
            label_visibility="collapsed",
            key="search-query",
        )

filtered_series = filter_series(series_list, selected_status, search_query)

if not series_list:
    st.info(
        "No series yet. Click '+ Add Series' or '✨ Quick Add with AI' to start tracking."
    )
elif not filtered_series:
    st.info("No series match your current filter or search.")
else:
    for idx, (genre_name, genre_items) in enumerate(group_by_genre(filtered_series)):
        count = len(genre_items)
        with st.container(key=f"genre-heading-{idx}"):
            st.markdown(f"#### {plain(genre_name)} &nbsp; :gray[· {count} series]")
        for row_start in range(0, count, 3):
            row_items = genre_items[row_start : row_start + 3]
            cols = st.columns(3, gap="medium")
            for col, item in zip(cols, row_items, strict=False):
                with col:
                    render_poster_card(item)

active_modal = st.session_state.get("active_modal")
if active_modal == "add":
    add_series_dialog()
elif active_modal == "ai":
    quick_add_ai_dialog()
elif isinstance(active_modal, tuple) and active_modal[0] == "edit":
    target_id = active_modal[1]
    target_item = next((s for s in series_list if s["id"] == target_id), None)
    if target_item is not None:
        edit_series_dialog(target_item)
    else:
        st.session_state.pop("active_modal", None)
