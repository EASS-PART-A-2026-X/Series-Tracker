import html
from pathlib import Path

import streamlit as st

import api
from helpers import (
    BRAND_ICON_SVG,
    FILTER_PILLS,
    FORM_FIELD_SUFFIXES,
    STATUS_OPTIONS,
    cover_gradient,
    fallback_monogram,
    filter_series,
    group_by_genre,
    normalized_status,
    plain,
    safe_html,
    safe_image_url,
    status_badge_style,
)

st.set_page_config(page_title="Series Tracker", page_icon="📺", layout="wide")

CUSTOM_CSS = Path(__file__).with_name("styles.css").read_text(encoding="utf-8")
st.markdown(f"<style>\n{CUSTOM_CSS}\n</style>", unsafe_allow_html=True)


def clear_form_state(prefix: str) -> None:
    """Clear Streamlit widget state for a form prefix so reopened modals stay fresh."""
    for suffix in FORM_FIELD_SUFFIXES:
        st.session_state.pop(f"{prefix}-{suffix}", None)


def close_modal() -> None:
    modal = st.session_state.pop("active_modal", None)
    if isinstance(modal, tuple) and modal[0] == "edit":
        clear_form_state(f"edit-{modal[1]}")


def notify(message: str) -> None:
    """Remember a success message, close any modal, and rerun for fresh data."""
    close_modal()
    st.session_state["notice"] = message
    st.rerun()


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
                clear_form_state("add")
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
            if not text.strip():
                st.warning("Paste some series text before extracting.")
            else:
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
                if not changes["title"].strip():
                    st.warning("Give the series a title before saving.")
                else:
                    updated = api.update_series(sid, changes)
                    notify(f"Saved {plain(updated['title'])}.")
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
                        clear_form_state(f"edit-{sid}")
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
                    clear_form_state(f"edit-{sid}")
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
                        clear_form_state(f"edit-{sid}")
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
        close_modal()
