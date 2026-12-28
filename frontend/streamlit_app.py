import base64
import html
from functools import lru_cache
from pathlib import Path

import streamlit as st

import api
from helpers import (
    BRAND_ICON_SVG,
    EMPTY_LIST_ICON_SVG,
    EMPTY_SEARCH_ICON_SVG,
    FILTER_PILLS,
    FORM_FIELD_SUFFIXES,
    SORT_OPTIONS,
    STATUS_OPTIONS,
    available_genres,
    card_caption,
    cover_gradient,
    fallback_monogram,
    filter_series,
    normalized_status,
    plain,
    safe_html,
    safe_image_url,
    sort_series,
    status_badge_icon_svg,
    status_badge_style,
)

FRONTEND_DIR = Path(__file__).parent

st.set_page_config(page_title="Series Tracker", page_icon="📺", layout="wide")


@lru_cache(maxsize=1)
def _load_dashboard_css() -> str:
    return (FRONTEND_DIR / "styles.css").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _load_login_css() -> str:
    return (FRONTEND_DIR / "login_styles.css").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _load_hero_data_uri() -> str:
    hero_bytes = (FRONTEND_DIR / "assets" / "login-hero.jpg").read_bytes()
    hero_b64 = base64.b64encode(hero_bytes).decode("ascii")
    return f"data:image/jpeg;base64,{hero_b64}"


def clear_form_state(prefix: str) -> None:
    """Clear Streamlit widget state for a form prefix so reopened modals stay fresh."""
    for suffix in FORM_FIELD_SUFFIXES:
        st.session_state.pop(f"{prefix}-{suffix}", None)


def close_modal() -> None:
    modal = st.session_state.pop("active_modal", None)
    if isinstance(modal, tuple) and modal[0] == "edit":
        clear_form_state(f"edit-{modal[1]}")


def set_auth(result: api.AuthResult) -> None:
    close_modal()
    st.session_state["auth_token"] = result["token"]
    st.session_state["auth_user"] = result["user"]
    st.session_state.pop("auth_notice", None)


def clear_auth(notice: str | None = None) -> None:
    close_modal()
    st.session_state.pop("auth_token", None)
    st.session_state.pop("auth_user", None)
    st.session_state.pop("notice", None)
    if notice:
        st.session_state["auth_notice"] = notice


def current_token() -> str:
    return str(st.session_state["auth_token"])


def handle_unauthorized() -> None:
    clear_auth("Your session expired. Please sign in again.")
    st.rerun()


def notify(message: str) -> None:
    """Remember a success message, close any modal, and rerun for fresh data."""
    close_modal()
    st.session_state["notice"] = message
    st.rerun()


def render_brand_html() -> str:
    return (
        "<div class='navbar-brand'>"
        f"<span class='navbar-brand-icon'>{BRAND_ICON_SVG}</span>"
        "<span class='navbar-brand-text'>"
        "<span class='brand-series'>Series</span> "
        "<span class='brand-tracker'>Tracker</span>"
        "</span>"
        "</div>"
    )


def render_auth_screen() -> None:
    st.markdown(f"<style>\n{_load_login_css()}\n</style>", unsafe_allow_html=True)

    mode = st.session_state.get("auth_mode", "login")
    if mode not in ("login", "signup"):
        mode = "login"

    with st.container(key="auth-split"):
        hero_col, form_col = st.columns([1, 1], gap=None)

        with hero_col:
            st.markdown(
                "<div class='auth-hero-panel'>"
                f"<img class='auth-hero-img' src='{_load_hero_data_uri()}' "
                "alt='Series Tracker — Track Your TV Series Watch Progress' />"
                "</div>",
                unsafe_allow_html=True,
            )

        with form_col, st.container(key="auth-form-shell"):
            heading = "Login" if mode == "login" else "Sign up"
            st.markdown(
                f"<h1 class='auth-heading'>{heading}</h1>",
                unsafe_allow_html=True,
            )

            if mode == "login":
                with st.form("login-form", border=False, enter_to_submit=True):
                    username = st.text_input(
                        "Username",
                        max_chars=50,
                        placeholder="Username",
                        label_visibility="collapsed",
                        key="login-username",
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        max_chars=128,
                        placeholder="Password",
                        label_visibility="collapsed",
                        key="login-password",
                    )
                    login_clicked = st.form_submit_button(
                        "Login",
                        key="login-submit",
                        width="stretch",
                        type="primary",
                    )

                if login_clicked:
                    if not username.strip() or not password:
                        st.warning("Enter both username and password.")
                    else:
                        try:
                            result = api.login(username.strip(), password)
                        except api.BackendError as exc:
                            st.error(str(exc))
                        else:
                            set_auth(result)
                            st.rerun()

                if auth_notice := st.session_state.pop("auth_notice", None):
                    st.markdown(
                        f"<p class='auth-status-notice'>{safe_html(auth_notice)}</p>",
                        unsafe_allow_html=True,
                    )

                with st.container(key="auth-footer"):
                    text_col, link_col = st.columns(
                        [1, 1], gap=None, vertical_alignment="center"
                    )
                    with text_col:
                        st.markdown(
                            "<p class='auth-footer-label'>Don't have an account?</p>",
                            unsafe_allow_html=True,
                        )
                    with link_col:
                        if st.button(
                            "Sign up",
                            key="switch-to-signup",
                            type="tertiary",
                        ):
                            st.session_state["auth_mode"] = "signup"
                            st.rerun()
            else:
                with st.form("register-form", border=False, enter_to_submit=True):
                    new_username = st.text_input(
                        "Username",
                        max_chars=50,
                        placeholder="Username",
                        label_visibility="collapsed",
                        key="register-username",
                    )
                    with st.container(key="register-password-group"):
                        new_password = st.text_input(
                            "Password",
                            type="password",
                            max_chars=128,
                            placeholder="Password",
                            label_visibility="collapsed",
                            key="register-password",
                        )
                        st.markdown(
                            "<p class='auth-field-hint'>At least 6 characters</p>",
                            unsafe_allow_html=True,
                        )
                    confirm_password = st.text_input(
                        "Confirm password",
                        type="password",
                        max_chars=128,
                        placeholder="Confirm password",
                        label_visibility="collapsed",
                        key="register-confirm",
                    )
                    register_clicked = st.form_submit_button(
                        "Sign up",
                        key="register-submit",
                        width="stretch",
                        type="primary",
                    )

                if register_clicked:
                    if not new_username.strip() or not new_password:
                        st.warning("Choose a username and password.")
                    elif len(new_password) < 6:
                        st.warning("Password must be at least 6 characters.")
                    elif new_password != confirm_password:
                        st.warning("Passwords do not match.")
                    else:
                        try:
                            result = api.register(new_username.strip(), new_password)
                        except api.BackendError as exc:
                            st.error(str(exc))
                        else:
                            st.session_state["auth_mode"] = "login"
                            set_auth(result)
                            st.rerun()

                with st.container(key="auth-footer"):
                    text_col, link_col = st.columns(
                        [1, 1], gap=None, vertical_alignment="center"
                    )
                    with text_col:
                        st.markdown(
                            "<p class='auth-footer-label'>Already have an account?</p>",
                            unsafe_allow_html=True,
                        )
                    with link_col:
                        if st.button(
                            "Login",
                            key="switch-to-login",
                            type="tertiary",
                        ):
                            st.session_state["auth_mode"] = "login"
                            st.rerun()


def status_selector(key: str, item: api.Series | None = None) -> str:
    """Render reactive Status selector above the form so Plan to Watch toggles progress fields."""
    current_status = (item.get("status") if item else None) or "Watching"
    options = (
        STATUS_OPTIONS
        if current_status in STATUS_OPTIONS
        else [*STATUS_OPTIONS, current_status]
    )
    return st.selectbox(
        "Status",
        options,
        index=options.index(current_status),
        key=f"{key}-status",
    )


def series_fields(
    key: str,
    status: str,
    item: api.Series | None = None,
    *,
    include_image_url: bool = True,
) -> dict:
    """Draw series form inputs and return a backend-ready payload dict."""
    s: dict = dict(item) if item else {}
    col_title, col_genre = st.columns([1.4, 1.0])
    with col_title:
        title = st.text_input(
            "Title",
            s.get("title", ""),
            max_chars=200,
            required=True,
            placeholder="e.g. Severance",
            key=f"{key}-title",
        )
    with col_genre:
        genre = st.text_input(
            "Genre",
            s.get("genre", ""),
            max_chars=100,
            placeholder="e.g. Sci-Fi, Drama, Anime",
            key=f"{key}-genre",
        )

    if status.strip().lower() == "plan to watch":
        season = int(s.get("season", 1))
        episode = int(s.get("episode", 0))
        st.caption(
            "Not started yet — season and episode tracking will appear once you switch to Watching or Completed."
        )
    else:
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

    image_url_raw = ""
    if include_image_url:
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
    if include_image_url:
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
    status = status_selector("add")
    with st.form("add"):
        new_item = series_fields("add", status)
        submitted = st.form_submit_button(
            "Add series", key="add-submit", width="stretch", type="primary"
        )
        if submitted and not new_item["title"].strip():
            st.warning("Give the series a title before saving.")
        elif submitted:
            try:
                created = api.create_series(new_item, current_token())
            except api.UnauthorizedError:
                handle_unauthorized()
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
                        created = api.create_from_text(text, current_token())
                except api.UnauthorizedError:
                    handle_unauthorized()
                except api.BackendError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.pop("paste-text", None)
                    notify(f"Added {plain(created['title'])} from your text.")


@st.dialog("Edit Series", on_dismiss=close_modal)
def edit_series_dialog(item: api.Series) -> None:
    sid = item["id"]
    title_safe = plain(item["title"])
    status = status_selector(f"edit-{sid}", item)
    with st.form(f"edit-{sid}"):
        changes = series_fields(f"edit-{sid}", status, item, include_image_url=False)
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
                    updated = api.update_series(sid, changes, current_token())
                    notify(f"Saved {plain(updated['title'])}.")
            if delete:
                api.delete_series(sid, current_token())
                notify(f"Deleted {title_safe}.")
        except api.UnauthorizedError:
            handle_unauthorized()
        except api.BackendError as exc:
            st.error(str(exc))


def _increment_episode(sid: int, episode: int) -> None:
    try:
        updated = api.update_series(
            sid, {"episode": min(episode + 1, 5000)}, current_token()
        )
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(
            f"Updated {plain(updated['title'])} to "
            f"S{updated['season']}E{updated['episode']}."
        )


def _start_watching(sid: int) -> None:
    try:
        updated = api.update_series(
            sid, {"status": "Watching", "season": 1, "episode": 1}, current_token()
        )
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(
            f"Started watching {plain(updated['title'])} "
            f"(S{updated['season']}E{updated['episode']})."
        )


def _move_to_waiting(sid: int) -> None:
    try:
        updated = api.update_series(sid, {"status": "Waiting"}, current_token())
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(f"Moved {plain(updated['title'])} to Waiting.")


def _start_new_season(sid: int, season: int) -> None:
    next_season = min(season + 1, 500)
    try:
        updated = api.update_series(
            sid,
            {"status": "Watching", "season": next_season, "episode": 1},
            current_token(),
        )
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(
            f"Started Season {updated['season']} of {plain(updated['title'])} "
            f"(S{updated['season']}E{updated['episode']})."
        )


def _mark_completed(sid: int) -> None:
    try:
        updated = api.update_series(sid, {"status": "Completed"}, current_token())
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(f"Marked {plain(updated['title'])} as Completed.")


def _delete_item(sid: int, title: str) -> None:
    try:
        api.delete_series(sid, current_token())
    except api.UnauthorizedError:
        handle_unauthorized()
    except api.BackendError as exc:
        st.error(str(exc))
    else:
        clear_form_state(f"edit-{sid}")
        notify(f"Deleted {plain(title)}.")


def render_navbar(series_list: list[api.Series] | None) -> str:
    brand_html = render_brand_html()
    with st.container(key="top-navbar"), st.container(key="top-navbar-inner"):
        if series_list is None:
            st.markdown(brand_html, unsafe_allow_html=True)
            return ""

        user = st.session_state.get("auth_user") or {}
        username = safe_html(str(user.get("username") or "user"))
        total = len(series_list)
        watching = sum(1 for s in series_list if normalized_status(s) == "watching")
        waiting = sum(1 for s in series_list if normalized_status(s) == "waiting")
        completed = sum(1 for s in series_list if normalized_status(s) == "completed")
        waiting_part = f" &middot; {waiting} Waiting" if waiting else ""

        brand_col, actions_col = st.columns([1.0, 2.3], vertical_alignment="center")
        with brand_col:
            st.markdown(brand_html, unsafe_allow_html=True)
        with actions_col, st.container(key="navbar-actions"):
            search_col, ai_col, avatar_col = st.columns(
                [2.5, 1.5, 0.45], gap="small", vertical_alignment="center"
            )
            with search_col:
                search_query = st.text_input(
                    "Search title",
                    placeholder="Search title",
                    label_visibility="collapsed",
                    key="search-query",
                )
            with ai_col:
                if st.button(
                    "Quick Add with AI",
                    icon=":material/auto_awesome:",
                    key="open-ai-modal",
                ):
                    st.session_state["active_modal"] = "ai"
            with (
                avatar_col,
                st.container(key="user-avatar-popover"),
                st.popover(
                    "",
                    icon=":material/person:",
                    help=f"Account (@{username})",
                ),
            ):
                st.markdown(
                    "<div class='popover-account-card'>"
                    f"<div class='popover-user'>@{username}</div>"
                    "<div class='popover-stats'>"
                    f"<strong>{total} Total</strong> &middot; "
                    f"{watching} Watching{waiting_part} &middot; "
                    f"{completed} Completed"
                    "</div>"
                    "</div>",
                    unsafe_allow_html=True,
                )
                if st.button("Sign out", key="logout-btn", width="stretch"):
                    try:
                        api.logout(current_token())
                    except api.BackendError:
                        pass
                    clear_auth("You have been signed out.")
                    st.rerun()
        return search_query


def _render_poster_actions(item: api.Series) -> None:
    sid = item["id"]
    title = item.get("title") or "Untitled"
    status = normalized_status(item)
    with st.container(key=f"poster-actions-{sid}"):
        if status == "watching" and st.button(
            "Move to Waiting",
            icon=":material/schedule:",
            key=f"wait-btn-{sid}",
            help=f"Move {title} to Waiting",
        ):
            _move_to_waiting(sid)
        elif status == "waiting" and st.button(
            "Complete",
            icon=":material/check_circle:",
            key=f"complete-btn-{sid}",
            help=f"Mark {title} Completed",
        ):
            _mark_completed(sid)
        if st.button(
            "Edit",
            icon=":material/edit:",
            key=f"edit-btn-{sid}",
            help=f"Edit {title}",
        ):
            clear_form_state(f"edit-{sid}")
            st.session_state["active_modal"] = ("edit", sid)
        if st.button(
            "Delete",
            icon=":material/delete:",
            key=f"delete-btn-{sid}",
            help=f"Delete {title}",
        ):
            _delete_item(sid, title)


def _render_card_action_button(item: api.Series) -> None:
    sid = item["id"]
    title = item.get("title") or "Untitled"
    status = normalized_status(item)
    season = int(item.get("season", 1))
    episode = int(item.get("episode", 0))

    if status == "plan to watch":
        with st.container(key=f"inc-ep-active-{sid}"):
            if st.button(
                "Start",
                key=f"start-ep-{sid}",
                width="stretch",
                help=f"Start watching {title}",
            ):
                _start_watching(sid)
        return

    if status == "waiting":
        with st.container(key=f"inc-ep-waiting-{sid}"):
            if st.button(
                "New Season",
                key=f"new-season-{sid}",
                width="stretch",
                disabled=season >= 500,
                help=f"Start Season {season + 1}, Episode 1",
            ):
                _start_new_season(sid, season)
        return

    if status == "completed":
        with st.container(key=f"inc-ep-done-{sid}"):
            st.markdown(
                "<div class='card-done-pill' aria-label='Completed'>&#10003; Done</div>",
                unsafe_allow_html=True,
            )
        return

    with st.container(key=f"inc-ep-active-{sid}"):
        if st.button(
            "+1",
            key=f"inc-ep-{sid}",
            width="stretch",
            disabled=episode >= 5000,
            help=f"Mark episode {episode + 1} watched",
        ):
            _increment_episode(sid, episode)


def render_poster_card(item: api.Series) -> None:
    sid = item["id"]
    title = item.get("title") or "Untitled"
    genre = item.get("genre") or "Other"
    status_name = item.get("status") or "Watching"
    status_key = normalized_status(item)
    is_plan_to_watch = status_key == "plan to watch"
    season = int(item.get("season", 1))
    episode = int(item.get("episode", 0))
    raw_notes = " ".join((item.get("notes") or "").split())

    gradient = cover_gradient(genre)
    badge = status_badge_style(status_name)
    badge_icon = status_badge_icon_svg(status_name)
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
        "<div class='poster-frame'>"
        f"<div class='poster-cover' style='background: {gradient};'>"
        f"{cover_inner}"
        f"<span class='card-status-badge' style='background: {badge['bg']}; "
        f"color: {badge['color']}; border: 1px solid {badge['border']};'>"
        f"{badge_icon}<span>{status_escaped}</span></span>"
        "</div>"
        "</div>"
    )

    with st.container(border=True, key=f"series-card-{sid}"):
        with st.container(key=f"poster-stage-{sid}"):
            st.markdown(poster_html, unsafe_allow_html=True)
            _render_poster_actions(item)
        with st.container(key=f"card-body-{sid}"):
            with st.container(key=f"card-title-{sid}"):
                st.markdown(plain(title))

            col_ratios = [2.45, 1.55] if status_key == "waiting" else [2.85, 1.25]
            meta_col, action_col = st.columns(col_ratios, vertical_alignment="center")
            with meta_col:
                if is_plan_to_watch:
                    st.markdown(
                        "<div class='card-unstarted'>Not started yet</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<div class='card-progress'>S{season:02d} &middot; E{episode:02d}</div>",
                        unsafe_allow_html=True,
                    )
                caption_text = card_caption(item)
                with st.container(key=f"card-note-{sid}"):
                    if status_key in ("completed", "waiting"):
                        tip_attr = (
                            f" title='{safe_html(raw_notes)}'" if raw_notes else ""
                        )
                        st.markdown(
                            f"<div class='card-status-note'{tip_attr}>{safe_html(caption_text)}</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(plain(caption_text) if caption_text else "\u00a0")
            with action_col:
                _render_card_action_button(item)


def render_empty_state(heading: str, subtitle: str, icon_svg: str) -> None:
    st.markdown(
        "<div class='empty-state-card'>"
        f"<div class='empty-state-badge'>{icon_svg}</div>"
        f"<h3 class='empty-state-title'>{safe_html(heading)}</h3>"
        f"<p class='empty-state-subtitle'>{safe_html(subtitle)}</p>"
        "</div>",
        unsafe_allow_html=True,
    )


if not st.session_state.get("auth_token"):
    render_auth_screen()
    st.stop()

st.markdown(f"<style>\n{_load_dashboard_css()}\n</style>", unsafe_allow_html=True)

try:
    with st.spinner("Loading series..."):
        series_list = api.list_series(current_token())
except api.UnauthorizedError:
    handle_unauthorized()
except api.BackendError as exc:
    render_navbar(None)
    with st.container(key="dashboard-main"):
        st.error(str(exc))
    st.stop()

search_query = render_navbar(series_list)

with st.container(key="dashboard-main"):
    if notice := st.session_state.pop("notice", None):
        st.success(notice)

    with st.container(key="page-header-row"):
        title_col, add_col = st.columns([2.35, 0.55], vertical_alignment="center")
        with title_col:
            st.markdown(
                "<div class='page-title-block'>"
                "<h1>My Series</h1>"
                "<p class='page-subtitle'>Track Your TV Series Watch Progress.</p>"
                "</div>",
                unsafe_allow_html=True,
            )
        with add_col:
            if st.button(
                "+ Add Series",
                key="open-add-modal",
                width="stretch",
            ):
                st.session_state["active_modal"] = "add"

    with st.container(key="controls-bar"):
        pill_col, tools_col = st.columns([1.8, 1.1], vertical_alignment="center")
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
        with tools_col, st.container(key="toolbar-dropdowns"):
            genre_options = ["All", *available_genres(series_list)]
            if st.session_state.get("genre-filter") not in genre_options:
                st.session_state["genre-filter"] = "All"
            genre_col, sort_col = st.columns(
                [1.0, 1.25], gap="small", vertical_alignment="center"
            )
            with genre_col:
                selected_genre = st.selectbox(
                    "Filter by genre",
                    genre_options,
                    index=0,
                    format_func=lambda g: "Genre: All" if g == "All" else f"Genre: {g}",
                    label_visibility="collapsed",
                    key="genre-filter",
                )
            with sort_col:
                sort_by = st.selectbox(
                    "Sort series",
                    SORT_OPTIONS,
                    index=0,
                    label_visibility="collapsed",
                    key="sort-order",
                )

    filtered_series = sort_series(
        filter_series(series_list, selected_status, search_query, selected_genre),
        sort_by,
    )

    if not series_list:
        render_empty_state(
            "Your list is empty",
            "Add your first show to start tracking your progress.",
            EMPTY_LIST_ICON_SVG,
        )
    elif not filtered_series:
        render_empty_state(
            "No matching series",
            "Try a different search or filter.",
            EMPTY_SEARCH_ICON_SVG,
        )
    else:
        with st.container(key="series-grid-container"):
            for row_start in range(0, len(filtered_series), 3):
                row_items = filtered_series[row_start : row_start + 3]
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
