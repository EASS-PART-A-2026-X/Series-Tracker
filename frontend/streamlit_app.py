import html
import string

import streamlit as st

import api

st.set_page_config(page_title="Series Tracker", page_icon="📺", layout="centered")

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;600;700&family=Inter:wght@400;500;600;700&display=swap');

/* Typography & layout width */
html, body, [class*="css"] {
    font-family: 'Inter', 'Heebo', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
.block-container {
    max-width: 860px !important;
    padding-top: 1.75rem !important;
    padding-bottom: 3rem !important;
}

/* Hero Header Block - strictly scoped */
.st-key-hero-banner,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) {
    background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%) !important;
    border-radius: 14px !important;
    border: none !important;
    padding: 1.5rem 1.75rem !important;
    box-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.15) !important;
    margin-bottom: 1.5rem !important;
}
.st-key-hero-banner h1,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner h1,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) h1 {
    color: #FFFFFF !important;
    font-weight: 700 !important;
    letter-spacing: -0.02em !important;
    margin: 0 0 0.25rem 0 !important;
}
.st-key-hero-banner [data-testid="stCaptionContainer"] p,
.st-key-hero-banner p,
div[data-testid="stVerticalBlockBorderWrapper"].st-key-hero-banner [data-testid="stCaptionContainer"] p,
div[data-testid="stVerticalBlockBorderWrapper"]:has(h1):not(:has([data-baseweb="tab-list"])) [data-testid="stCaptionContainer"] p {
    color: #93C5FD !important;
    font-size: 0.95rem !important;
    margin: 0 !important;
}

/* Automatic bidirectional text support (Hebrew + English) */
input, textarea, .stExpander summary, [data-testid="stExpander"] summary {
    unicode-bidi: plaintext;
    text-align: start;
}

/* Tab bar segmented control styling */
.stTabs [data-baseweb="tab-list"] {
    background-color: #E2E8F0 !important;
    padding: 4px !important;
    border-radius: 10px !important;
    gap: 4px !important;
    margin-bottom: 1.25rem !important;
    border-bottom: none !important;
    display: inline-flex !important;
}
.stTabs [data-baseweb="tab"] {
    padding: 8px 18px !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    font-size: 0.9rem !important;
    background-color: transparent !important;
    border: none !important;
    transition: all 0.15s ease !important;
}
.stTabs [data-baseweb="tab"] p,
.stTabs [data-baseweb="tab"] span,
.stTabs [data-baseweb="tab"] div {
    color: #334155 !important;
    font-weight: 500 !important;
}
.stTabs [data-baseweb="tab"]:hover p,
.stTabs [data-baseweb="tab"]:hover span,
.stTabs [data-baseweb="tab"]:hover div {
    color: #0F172A !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] {
    background-color: #FFFFFF !important;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.12) !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] p,
.stTabs [data-baseweb="tab"][aria-selected="true"] span,
.stTabs [data-baseweb="tab"][aria-selected="true"] div {
    color: #1D4ED8 !important;
    font-weight: 600 !important;
}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {
    display: none !important;
    height: 0 !important;
    opacity: 0 !important;
}

/* KPI summary cards */
.kpi-grid {
    display: flex;
    gap: 14px;
    margin-bottom: 1.25rem;
}
.kpi-card {
    flex: 1;
    padding: 14px 18px;
    border-radius: 10px;
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
}
.kpi-card-blue {
    border-top: 4px solid #2563EB;
}
.kpi-card-teal {
    border-top: 4px solid #0D9488;
}
.kpi-card-amber {
    border-top: 4px solid #D97706;
}
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748B;
    margin-bottom: 4px;
}
.kpi-value {
    font-size: 1.75rem;
    font-weight: 700;
    color: #0F172A;
    line-height: 1.1;
}

/* Elevated Expanders & Forms */
.stExpander, [data-testid="stExpander"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
    margin-bottom: 0.75rem !important;
    transition: box-shadow 0.15s ease, border-color 0.15s ease;
}
.stExpander:hover, [data-testid="stExpander"]:hover {
    border-color: #CBD5E1 !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08) !important;
}
.stExpander summary, [data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: #1E293B !important;
    padding: 0.75rem 1rem !important;
}
[data-testid="stForm"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 12px !important;
    padding: 1.25rem !important;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04) !important;
}

/* Genre, Progress & Status badges */
.badge-container {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-bottom: 0.85rem;
}
.badge {
    display: inline-flex;
    align-items: center;
    font-size: 0.8rem;
    padding: 3px 10px;
    border-radius: 9999px;
    line-height: 1.4;
}
.badge-progress {
    background-color: #F1F5F9;
    color: #475569;
    border: 1px solid #E2E8F0;
    font-weight: 500;
}

/* Delete button styling with distinct red warning */
div[data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) button {
    border: 1px solid #FCA5A5 !important;
    color: #DC2626 !important;
    background-color: #FEF2F2 !important;
    font-weight: 500 !important;
}
div[data-testid="stForm"] div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:nth-child(2) button:hover {
    border-color: #EF4444 !important;
    color: #B91C1C !important;
    background-color: #FEE2E2 !important;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

with st.container(border=True, key="hero-banner"):
    st.title("Series Tracker")
    st.caption(
        "Track active TV series, log your latest episode in one click, and extract airing notes with AI."
    )

STATUS_OPTIONS = [
    "Watching",
    "Waiting for New Episodes",
    "On Hold",
    "Plan to Watch",
    "Completed",
    "Dropped",
]

WAITING_STATUSES = frozenset(
    {"waiting for new episodes", "airing/waiting", "airing / waiting", "waiting"}
)

GENRE_PALETTES = {
    "sci-fi": {"bg": "#DBEAFE", "color": "#1E40AF", "border": "#BFDBFE"},
    "מדע בדיוני": {"bg": "#DBEAFE", "color": "#1E40AF", "border": "#BFDBFE"},
    "drama": {"bg": "#EDE9FE", "color": "#5B21B6", "border": "#DDD6FE"},
    "דרמה": {"bg": "#EDE9FE", "color": "#5B21B6", "border": "#DDD6FE"},
    "anime": {"bg": "#FFE4E6", "color": "#9F1239", "border": "#FECDD3"},
    "אנימה": {"bg": "#FFE4E6", "color": "#9F1239", "border": "#FECDD3"},
    "comedy": {"bg": "#FEF3C7", "color": "#92400E", "border": "#FDE68A"},
    "קומדיה": {"bg": "#FEF3C7", "color": "#92400E", "border": "#FDE68A"},
    "thriller": {"bg": "#FFEDD5", "color": "#9A3412", "border": "#FED7AA"},
    "מתח": {"bg": "#FFEDD5", "color": "#9A3412", "border": "#FED7AA"},
    "documentary": {"bg": "#D1FAE5", "color": "#065F46", "border": "#A7F3D0"},
    "דוקומנטרי": {"bg": "#D1FAE5", "color": "#065F46", "border": "#A7F3D0"},
    "crime": {"bg": "#CCFBF1", "color": "#115E59", "border": "#99F6E4"},
    "פשע": {"bg": "#CCFBF1", "color": "#115E59", "border": "#99F6E4"},
}

STATUS_PALETTES = {
    "watching": {"bg": "#DBEAFE", "color": "#1D4ED8", "border": "#BFDBFE"},
    "waiting for new episodes": {
        "bg": "#CCFBF1",
        "color": "#0F766E",
        "border": "#99F6E4",
    },
    "airing/waiting": {"bg": "#CCFBF1", "color": "#0F766E", "border": "#99F6E4"},
    "completed": {"bg": "#D1FAE5", "color": "#065F46", "border": "#A7F3D0"},
    "plan to watch": {"bg": "#E0E7FF", "color": "#3730A3", "border": "#C7D2FE"},
    "on hold": {"bg": "#FEF3C7", "color": "#92400E", "border": "#FDE68A"},
    "dropped": {"bg": "#FEE2E2", "color": "#991B1B", "border": "#FECACA"},
}

FALLBACK_PALETTES = [
    {"bg": "#E0E7FF", "color": "#3730A3", "border": "#C7D2FE"},
    {"bg": "#FCE7F3", "color": "#9D174D", "border": "#FBCFE8"},
    {"bg": "#CFFAFE", "color": "#155E75", "border": "#A5F3FC"},
    {"bg": "#F1F5F9", "color": "#334155", "border": "#CBD5E1"},
]


def badge_style(value: str, palettes: dict[str, dict[str, str]]) -> dict[str, str]:
    normalized = value.strip().lower()
    if normalized in palettes:
        return palettes[normalized]
    idx = sum(ord(c) for c in normalized) % len(FALLBACK_PALETTES)
    return FALLBACK_PALETTES[idx]


MARKDOWN_ESCAPES = str.maketrans({c: "\\" + c for c in string.punctuation})


def plain(text: str) -> str:
    """Escape Markdown so user or model text is shown, not interpreted."""
    return text.translate(MARKDOWN_ESCAPES)


def notify(message: str) -> None:
    """Remember a success message, then rerun so lists show fresh data."""
    st.session_state["notice"] = message
    st.rerun()


def normalized_status(item: api.Series) -> str:
    return (item.get("status") or "").strip().lower()


def is_completed(item: api.Series) -> bool:
    return normalized_status(item) == "completed"


def series_label(item: api.Series) -> str:
    return (
        f"{plain(item['title'])} ({item['genre']}, "
        f"S{item['season']}E{item['episode']} · {item['status']})"
    )


def render_badges(item: api.Series) -> None:
    genre_name = item.get("genre", "") or "General"
    genre_safe = html.escape(genre_name)
    genre_style = badge_style(genre_name, GENRE_PALETTES)
    status_name = item.get("status", "") or "Watching"
    status_safe = html.escape(status_name)
    status_style = badge_style(status_name, STATUS_PALETTES)
    progress_safe = html.escape(f"S{item.get('season', 1)} · E{item.get('episode', 0)}")
    st.markdown(
        f"<div class='badge-container'>"
        f"<span class='badge' style='background-color: {genre_style['bg']}; color: {genre_style['color']}; border: 1px solid {genre_style['border']}; font-weight: 600;'>{genre_safe}</span> "
        f"<span class='badge badge-progress'>{progress_safe}</span> "
        f"<span class='badge' style='background-color: {status_style['bg']}; color: {status_style['color']}; border: 1px solid {status_style['border']}; font-weight: 600;'>{status_safe}</span>"
        f"</div>",
        unsafe_allow_html=True,
    )


def series_fields(key: str, item: api.Series | None = None) -> dict:
    """Draw the series inputs (inside a form) and return them as a request body."""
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
            value=s.get("season", 1),
            step=1,
            key=f"{key}-season",
        )
    with col_episode:
        episode = st.number_input(
            "Episode",
            min_value=0,
            max_value=5000,
            value=s.get("episode", 0),
            step=1,
            key=f"{key}-episode",
        )

    notes = st.text_area(
        "Notes",
        s.get("notes") or "",
        max_chars=2000,
        placeholder="Airing schedule, streaming platform, or exact stopping point...",
        key=f"{key}-notes",
    )
    return {
        "title": title,
        "genre": genre,
        "season": season,
        "episode": episode,
        "status": status,
        "notes": notes,
    }


def render_series_form(item: api.Series) -> None:
    sid = item["id"]
    title = plain(item["title"])
    with st.form(f"edit-{sid}"):
        render_badges(item)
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
                notify(f"Deleted {title}.")
        except api.BackendError as exc:
            st.error(str(exc))


if notice := st.session_state.pop("notice", None):
    st.success(notice)

try:
    with st.spinner("Loading series..."):
        series_list = api.list_series()
except api.BackendError as exc:
    st.error(str(exc))
    st.stop()

browse, add, paste = st.tabs(
    ["Series", "Add a series", "Paste a series"],
    key="series-tabs",
    on_change="rerun",
)

with browse:
    active_series = [s for s in series_list if not is_completed(s)]
    completed_series = [s for s in series_list if is_completed(s)]

    if not series_list:
        st.info("No series yet. Add one in the 'Add a series' tab.")
    else:
        watching_count = sum(
            1 for s in active_series if normalized_status(s) == "watching"
        )
        waiting_count = sum(
            1 for s in active_series if normalized_status(s) in WAITING_STATUSES
        )
        total_active = len(active_series)
        kpi_html = (
            f"<div class='kpi-grid'>"
            f"<div class='kpi-card kpi-card-blue'>"
            f"<div class='kpi-label'>Currently Watching</div>"
            f"<div class='kpi-value'>{watching_count}</div>"
            f"</div>"
            f"<div class='kpi-card kpi-card-teal'>"
            f"<div class='kpi-label'>Waiting for New Episodes</div>"
            f"<div class='kpi-value'>{waiting_count}</div>"
            f"</div>"
            f"<div class='kpi-card kpi-card-amber'>"
            f"<div class='kpi-label'>Total Active</div>"
            f"<div class='kpi-value'>{total_active}</div>"
            f"</div>"
            f"</div>"
        )
        st.markdown(kpi_html, unsafe_allow_html=True)

        if not active_series:
            st.info(
                "No active series right now. Check the Completed Archive below "
                "or add one in the 'Add a series' tab."
            )

    for item in active_series:
        sid = item["id"]
        label = series_label(item)
        exp_col, btn_col = st.columns([5, 1], vertical_alignment="center")
        with exp_col, st.expander(label):
            render_series_form(item)
        with btn_col:
            ep = int(item.get("episode", 0))
            if st.button(
                "+1 Ep",
                key=f"inc-ep-{sid}",
                width="stretch",
                disabled=ep >= 5000,
                help=f"Mark episode {ep + 1} watched",
            ):
                try:
                    updated = api.update_series(sid, {"episode": min(ep + 1, 5000)})
                except api.BackendError as exc:
                    st.error(str(exc))
                else:
                    notify(
                        f"Updated {plain(updated['title'])} to "
                        f"S{updated['season']}E{updated['episode']}."
                    )

    if completed_series:
        with st.expander(
            f"Completed Archive ({len(completed_series)})", expanded=False
        ):
            for item in completed_series:
                with st.container(border=True):
                    st.markdown(f"**{series_label(item)}**")
                    render_series_form(item)

with add, st.form("add", clear_on_submit=True):
    st.markdown("##### New Series Details")
    st.caption(
        "Enter the series details manually. Active series appear in the main watchlist; "
        "completed shows are stored in the Completed Archive."
    )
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
            notify(f"Added {plain(created['title'])}.")

with paste:
    st.markdown("##### AI Series Extraction")
    st.caption(
        "Paste unstructured text describing a TV series or anime. "
        "The AI agent extracts the title, genre, season, episode, status, and "
        "airing/platform/stopping-point notes automatically."
    )
    with st.container(border=True):
        st.markdown("**Supported Genres, Statuses & Example Text**")
        st.caption(
            "Genres: `Action` • `Animation` • `Anime` • `Comedy` • `Crime` • `Documentary` • "
            "`Drama` • `Fantasy` • `Horror` • `Mystery` • `Romance` • `Sci-Fi` • `Thriller` • `Other`"
        )
        st.caption(
            "Statuses: `Watching` • `Waiting for New Episodes` • `On Hold` • "
            "`Plan to Watch` • `Completed` • `Dropped`"
        )
        st.caption(
            "Example: *Watching Severance on Apple TV+ — stopped at S2E4 minute 20; "
            "new episodes air every Friday.*"
        )
    with st.form("paste"):
        text = st.text_area(
            "Series text",
            height=200,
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
                notify(f"Added {plain(created['title'])} from your text.")
